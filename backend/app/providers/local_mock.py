"""Local mock AI provider for Frostline - clearly labeled for development only.

⚠️  THIS IS A MOCK PROVIDER FOR LOCAL DEVELOPMENT ONLY.
    DO NOT USE IN PRODUCTION. It provides deterministic responses
    for testing without requiring AWS credentials or Bedrock access.
"""

import re
from typing import Optional

from ..models.ai_extraction import (
    AIExtractionResult,
    AIStructuredData,
    SimilarityResult,
)
from ..models.incident import IncidentCategory, IncidentPriority
from .base import AIProvider


class LocalMockProvider(AIProvider):
    """Deterministic mock AI provider for local development.

    This provider uses keyword-based heuristics to simulate AI extraction
    and similarity calculation. It is CLEARLY LABELED as a mock and
    should NEVER be used in production.
    """

    @property
    def provider_name(self) -> str:
        return "local-mock"

    # Keywords for category detection (mapped to canonical contract categories)
    CATEGORY_KEYWORDS = {
        IncidentCategory.ICE: [
            "ice", "icy", "black ice", "frozen", "slippery", "frost",
            "glaze", "sleet", "freezing rain",
        ],
        IncidentCategory.SNOW: [
            "snow", "snowfall", "blizzard", "accumulation", "plow",
            "shovel", "snowdrift", "whiteout", "flurry",
        ],
        IncidentCategory.HEATING: [
            "heating", "heat", "boiler", "furnace", "radiator",
            "hvac", "thermostat", "cold building", "no heat", "temperature",
        ],
        IncidentCategory.POWER: [
            "power", "electricity", "outage", "blackout", "generator",
            "electrical", "circuit", "transformer", "lights out", "wire",
            "spark", "short", "breaker",
        ],
        IncidentCategory.ACCESSIBILITY: [
            "accessible", "accessibility", "ramp", "lift",
            "wheelchair", "mobility", "handicap", "ada", "pathway",
        ],
        IncidentCategory.OTHER: [
            "roof", "wall", "floor", "ceiling", "window", "door",
            "structural", "foundation", "crack", "damage", "repair",
            "elevator", "stairs", "handrail",
            "broken", "cold air", "letting in",
            "water", "leak", "pipe", "plumbing", "faucet", "drain",
            "flood", "drip", "burst", "pressure", "sewage",
        ],
    }

    # Urgency/severity indicators
    SEVERITY_KEYWORDS = {
        "critical": [
            "emergency", "critical", "immediate", "dangerous", "hazard",
            "injury", "injured", "life", "death", "evacuation", "unsafe", "fall",
        ],
        "high": [
            "urgent", "serious", "major", "significant", "blocked",
            "trapped", "stranded", "fire", "smoke", "gas", "chemical",
        ],
        "medium": [
            "moderate", "concern", "issue", "problem", "malfunction",
            "broken", "not working", "failed", "failure",
        ],
        "low": [
            "minor", "small", "cosmetic", "annoyance", "inconvenience",
        ],
    }

    # Population/affected people indicators
    POPULATION_KEYWORDS = {
        "many": ["campus wide", "entire campus", "whole campus", "all buildings", "many people", "hundreds"],
        "several": ["building", "hall", "center", "library", "dorm", "facility", "floor", "wing"],
        "few": ["room", "office", "area", "zone", "section", "single"],
    }

    # Location sensitivity indicators
    LOCATION_SENSITIVITY = {
        "high": ["laboratory", "lab", "server room", "data center", "electrical room", "mechanical room", "chemical"],
        "medium": ["classroom", "lecture", "library", "dormitory", "dorm", "cafeteria", "kitchen", "clinic"],
        "low": ["storage", "closet", "garage", "parking", "outdoor", "walkway", "sidewalk"],
    }

    def __init__(self):
        self._call_count = 0

    async def extract_structured_data(
        self, raw_text: str, context: Optional[dict] = None
    ) -> AIExtractionResult:
        """Extract structured data using keyword heuristics."""
        self._call_count += 1

        text_lower = raw_text.lower()

        # Determine category
        category = self._detect_category(text_lower)

        # Determine severity
        severity = self._detect_severity(text_lower)

        # Estimate affected people
        affected_people = self._estimate_affected_people(text_lower)

        # Determine location sensitivity
        location_sensitivity = self._detect_location_sensitivity(text_lower)

        # Extract urgency indicators
        urgency_indicators = self._extract_urgency_indicators(text_lower)

        # Generate title (first sentence or first 80 chars)
        title = self._generate_title(raw_text)

        # Generate description (cleaned raw text)
        description = self._clean_description(raw_text)

        # Extract location
        location = self._extract_location(raw_text, context)

        # Determine suggested priority based on severity and category
        suggested_priority = self._suggest_priority(severity, category, affected_people)

        # Calculate confidence based on keyword matches
        confidence = self._calculate_confidence(text_lower, category, urgency_indicators)

        structured_data = AIStructuredData(
            title=title,
            description=description,
            location=location,
            category=category,
            urgency_indicators=urgency_indicators,
            affected_people_estimate=affected_people,
            location_sensitivity=location_sensitivity,
            suggested_priority=suggested_priority,
        )

        return AIExtractionResult(
            structured_data=structured_data,
            confidence=confidence,
            provider=self.provider_name,
            raw_response=f"Mock extraction (call #{self._call_count})",
        )

    def _detect_category(self, text: str) -> IncidentCategory:
        """Detect incident category from keywords."""
        scores = {}
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[category] = score

        if not scores:
            return IncidentCategory.OTHER

        return max(scores, key=scores.get)

    def _detect_severity(self, text: str) -> str:
        """Detect severity from keywords."""
        for severity, keywords in self.SEVERITY_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                return severity
        return "low"  # Default conservative

    def _estimate_affected_people(self, text: str) -> Optional[int]:
        """Estimate number of affected people."""
        for level, keywords in self.POPULATION_KEYWORDS.items():
            if any(kw in text for kw in keywords):
                if level == "many":
                    return 50
                elif level == "several":
                    return 15
                elif level == "few":
                    return 3
        return None

    def _detect_location_sensitivity(self, text: str) -> Optional[str]:
        """Detect location sensitivity."""
        for level, keywords in self.LOCATION_SENSITIVITY.items():
            if any(kw in text for kw in keywords):
                return level
        return None

    def _extract_urgency_indicators(self, text: str) -> list[str]:
        """Extract urgency indicators from text."""
        all_keywords = []
        for keywords in self.SEVERITY_KEYWORDS.values():
            all_keywords.extend(keywords)
        return [kw for kw in all_keywords if kw in text]

    def _generate_title(self, raw_text: str) -> str:
        """Generate a concise title from raw text."""
        # Drop entire "Location:" first line (frontend format: "Location: <building>[, <room>]\n\n<description>")
        stripped = raw_text.strip()
        if stripped.lower().startswith("location:"):
            newline_idx = stripped.find("\n")
            if newline_idx != -1:
                stripped = stripped[newline_idx + 1:].strip()
            else:
                stripped = ""
            raw_text = stripped

        # Try to get first sentence
        sentences = re.split(r"[.!?]+", raw_text.strip())
        first_sentence = sentences[0].strip() if sentences else raw_text.strip()

        # Truncate if too long
        if len(first_sentence) > 80:
            return first_sentence[:77] + "..."

        return first_sentence or "Incident Report"

    def _clean_description(self, raw_text: str) -> str:
        """Clean and format description."""
        # Remove extra whitespace
        cleaned = re.sub(r"\s+", " ", raw_text.strip())
        return cleaned[:5000]

    def _extract_location(self, raw_text: str, context: Optional[dict]) -> str:
        """Extract location from text or context."""
        # Check context first
        if context and context.get("location"):
            loc = context["location"]
            if isinstance(loc, dict):
                building = loc.get("building", "")
                room = loc.get("room", "")
                if room:
                    return f"{building}, {room}"
                return building
            return str(loc)[:200]

        # Check for "Location:" prefix on first line (frontend format: "Location: <building>[, <room>]\n\n<description>")
        first_line = raw_text.split("\n", 1)[0].strip()
        if first_line.lower().startswith("location:"):
            location_part = first_line[len("Location:"):].strip()
            if location_part:
                return location_part

        # Common location patterns
        location_patterns = [
            r"(?:at|in|near|by|outside|inside)\s+([A-Z][a-zA-Z\s]+(?:Hall|Building|Center|Library|Dorm|Lot|Quad|Room|Office|Floor|Wing))",
            r"([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?\s+(?:Hall|Building|Center|Library|Dorm|Lot|Quad|Room|Office|Floor|Wing))",
        ]

        building = None
        room = None

        for pattern in location_patterns:
            match = re.search(pattern, raw_text)
            if match:
                location_text = match.group(1).strip()
                # Try to split into building and room
                parts = location_text.split()
                if len(parts) >= 2:
                    # Last part might be room/floor
                    if parts[-1].lower() in ("room", "floor", "wing", "office"):
                        room = " ".join(parts[-2:])
                        building = " ".join(parts[:-2])
                    else:
                        building = location_text
                else:
                    building = location_text
                break

        if room:
            return f"{building}, {room}"
        return building or "Location not specified"

    def _suggest_priority(
        self, severity: str, category: IncidentCategory, affected_people: Optional[int]
    ) -> IncidentPriority:
        """Suggest priority based on severity, category, and affected people."""
        # Base score from severity
        severity_scores = {
            "critical": 80,
            "high": 60,
            "medium": 40,
            "low": 20,
        }
        base_score = severity_scores.get(severity, 20)

        # Adjust for affected people
        if affected_people:
            if affected_people >= 50:
                base_score += 15
            elif affected_people >= 10:
                base_score += 10
            elif affected_people >= 5:
                base_score += 5

        # Adjust for high-risk categories
        high_risk_categories = {IncidentCategory.POWER, IncidentCategory.HEATING}
        if category in high_risk_categories:
            base_score += 5

        base_score = min(100, max(0, base_score))

        if base_score >= 80:
            return IncidentPriority.CRITICAL
        elif base_score >= 60:
            return IncidentPriority.HIGH
        elif base_score >= 30:
            return IncidentPriority.MEDIUM
        return IncidentPriority.LOW

    def _calculate_confidence(
        self, text: str, category: IncidentCategory, urgency_indicators: list[str]
    ) -> float:
        """Calculate confidence score (0-1)."""
        confidence = 0.5  # Base confidence

        # Category match bonus
        category_keywords = self.CATEGORY_KEYWORDS.get(category, [])
        matches = sum(1 for kw in category_keywords if kw in text)
        confidence += min(0.3, matches * 0.1)

        # Urgency indicator bonus
        confidence += min(0.2, len(urgency_indicators) * 0.05)

        return min(1.0, confidence)

    async def calculate_similarity(
        self, text1: str, text2: str, threshold: float = 0.85
    ) -> SimilarityResult:
        """Calculate similarity using Jaccard index on word sets."""
        self._call_count += 1

        # Normalize texts
        words1 = set(re.findall(r"\b\w+\b", text1.lower()))
        words2 = set(re.findall(r"\b\w+\b", text2.lower()))

        # Remove common stop words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "with", "by", "from", "is", "was", "are", "were", "been",
            "has", "have", "had", "will", "would", "could", "should", "may",
            "might", "can", "this", "that", "these", "those", "i", "you", "we",
            "they", "he", "she", "it", "my", "your", "our", "their", "his", "her",
        }
        words1 -= stop_words
        words2 -= stop_words

        if not words1 or not words2:
            score = 0.0
        else:
            intersection = words1 & words2
            union = words1 | words2
            score = len(intersection) / len(union)

        # Add reason if duplicate
        reason = None
        if score >= threshold:
            reason = "Similar keywords in title and description"

        return SimilarityResult(
            score=round(score, 4),
            is_duplicate=score >= threshold,
            threshold=threshold,
            provider=self.provider_name,
            reason=reason,
        )

    async def health_check(self) -> bool:
        """Mock provider is always healthy."""
        return True