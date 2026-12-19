"""AWS Bedrock AI provider for Frostline - production implementation.

Requires:
- AWS credentials with Bedrock access
- Appropriate model IDs (e.g., anthropic.claude-3-sonnet, amazon.titan-embed-text-v2)
- Proper error handling and retry logic
"""

import json
from typing import Optional

import boto3
from botocore.config import Config

from ..models.ai_extraction import (
    AIExtractionResult,
    AIStructuredData,
    SimilarityResult,
)
from ..models.incident import IncidentCategory, IncidentPriority
from .base import AIProvider


class BedrockProvider(AIProvider):
    """AWS Bedrock AI provider for production use.

    Requires AWS credentials with Bedrock permissions.
    Uses Claude for extraction and Titan for embeddings/similarity.
    """

    def __init__(
        self,
        region: str = "us-east-1",
        extraction_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0",
        embedding_model_id: str = "amazon.titan-embed-text-v2:0",
    ):
        self._region = region
        self._extraction_model_id = extraction_model_id
        self._embedding_model_id = embedding_model_id
        self._bedrock_runtime = None
        self._initialized = False

    def _initialize(self) -> None:
        """Lazy initialization of Bedrock client."""
        if not self._initialized:
            self._bedrock_runtime = boto3.client(
                "bedrock-runtime",
                region_name=self._region,
                config=Config(
                    retries={"max_attempts": 3, "mode": "adaptive"},
                    read_timeout=30,
                    connect_timeout=10,
                ),
            )
            self._initialized = True

    @property
    def provider_name(self) -> str:
        return "bedrock"

    async def extract_structured_data(
        self, raw_text: str, context: Optional[dict] = None
    ) -> AIExtractionResult:
        """Extract structured data using Bedrock Claude model."""
        self._initialize()

        prompt = self._build_extraction_prompt(raw_text, context)

        try:
            response = self._bedrock_runtime.invoke_model(
                modelId=self._extraction_model_id,
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 1500,
                    "temperature": 0.1,
                    "messages": [{"role": "user", "content": prompt}],
                }),
                contentType="application/json",
                accept="application/json",
            )

            response_body = json.loads(response["body"].read())
            content = response_body["content"][0]["text"]

            # Parse structured response
            structured_data, confidence = self._parse_extraction_response(content)

            return AIExtractionResult(
                structured_data=structured_data,
                confidence=confidence,
                provider=self.provider_name,
                raw_response=content,
            )

        except Exception as e:
            # In production, log error and fall back or raise
            raise RuntimeError(f"Bedrock extraction failed: {e}") from e

    def _build_extraction_prompt(self, raw_text: str, context: Optional[dict]) -> str:
        """Build prompt for structured extraction."""
        context_str = ""
        if context:
            context_str = f"\nContext: {json.dumps(context)}"

        return f"""Extract structured incident data from the following incident report.

Report: "{raw_text}"{context_str}

Return a JSON object with exactly these fields:
- title: concise title (max 200 chars)
- description: cleaned description (max 5000 chars)
- location: object with "building" and "room" fields (optional)
- category: one of [heating, water, electricity, infrastructure, sanitation, other]
- urgency_indicators: list of urgency keywords found
- affected_people_estimate: integer estimate or null
- location_sensitivity: one of [high, medium, low] or null
- suggested_priority: one of [low, medium, high, critical]

Respond with ONLY the JSON object, no markdown formatting."""

    def _parse_extraction_response(self, content: str) -> tuple[AIStructuredData, float]:
        """Parse the model's JSON response."""
        try:
            data = json.loads(content)

            location_data = data.get("location", {})
            if isinstance(location_data, dict):
                building = location_data.get("building", "")
                room = location_data.get("room", "")
                if room:
                    location = f"{building}, {room}"
                else:
                    location = building
            else:
                location = str(location_data)[:500]

            structured = AIStructuredData(
                title=data.get("title", "Untitled Incident")[:200],
                description=data.get("description", "")[:5000],
                location=location,
                category=IncidentCategory(data.get("category", "other")),
                urgency_indicators=data.get("urgency_indicators", []),
                affected_people_estimate=data.get("affected_people_estimate"),
                location_sensitivity=data.get("location_sensitivity"),
                suggested_priority=IncidentPriority(data.get("suggested_priority", "medium")),
            )

            # Confidence based on completeness
            confidence = 0.7
            if data.get("title") and data.get("description") and data.get("location"):
                confidence = 0.9
            return structured, confidence

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # Fallback parsing
            raise RuntimeError(f"Failed to parse Bedrock response: {e}") from e

    async def calculate_similarity(
        self, text1: str, text2: str, threshold: float = 0.85
    ) -> SimilarityResult:
        """Calculate similarity using Titan embeddings."""
        self._initialize()

        try:
            # Get embeddings for both texts
            embedding1 = self._get_embedding(text1)
            embedding2 = self._get_embedding(text2)

            # Cosine similarity
            score = self._cosine_similarity(embedding1, embedding2)

            reason = None
            if score >= threshold:
                reason = "High semantic similarity in incident descriptions"

            return SimilarityResult(
                score=round(score, 4),
                is_duplicate=score >= threshold,
                threshold=threshold,
                provider=self.provider_name,
                reason=reason,
            )

        except Exception as e:
            raise RuntimeError(f"Bedrock similarity calculation failed: {e}") from e

    def _get_embedding(self, text: str) -> list[float]:
        """Get embedding vector from Titan model."""
        response = self._bedrock_runtime.invoke_model(
            modelId=self._embedding_model_id,
            body=json.dumps({"inputText": text[:8000]}),
            contentType="application/json",
            accept="application/json",
        )
        response_body = json.loads(response["body"].read())
        return response_body["embedding"]

    def _cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        import math
        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot / (norm1 * norm2)

    async def health_check(self) -> bool:
        """Check Bedrock availability."""
        try:
            self._initialize()
            # Try a minimal embedding call
            self._bedrock_runtime.invoke_model(
                modelId=self._embedding_model_id,
                body=json.dumps({"inputText": "health check"}),
                contentType="application/json",
                accept="application/json",
            )
            return True
        except Exception:
            return False