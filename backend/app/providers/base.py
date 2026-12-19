"""Base AI provider interface for Frostline."""

from abc import ABC, abstractmethod
from typing import Optional

from ..models.ai_extraction import AIExtractionResult, AIStructuredData, SimilarityResult


class AIProvider(ABC):
    """Abstract base class for AI providers."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of this provider (e.g., 'local-mock', 'bedrock')."""
        pass

    @abstractmethod
    async def extract_structured_data(
        self, raw_text: str, context: Optional[dict] = None
    ) -> AIExtractionResult:
        """Extract structured incident data from raw text.

        Args:
            raw_text: The raw incident report text
            context: Optional context (e.g., location hints, time)

        Returns:
            AIExtractionResult with structured data and confidence
        """
        pass

    @abstractmethod
    async def calculate_similarity(
        self, text1: str, text2: str, threshold: float = 0.85
    ) -> SimilarityResult:
        """Calculate similarity between two incident texts.

        Args:
            text1: First text (title + description)
            text2: Second text (title + description)
            threshold: Similarity threshold for duplicate detection

        Returns:
            SimilarityResult with score and duplicate flag
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is healthy and available."""
        pass