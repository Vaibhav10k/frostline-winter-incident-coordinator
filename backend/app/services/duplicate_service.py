"""Duplicate detection service for Frostline."""

from typing import Optional
from uuid import UUID

from ..models.ai_extraction import SimilarityResult
from ..models.incident import Incident
from ..providers.base import AIProvider


class DuplicateDetectionService:
    """Service for detecting duplicate incidents."""

    def __init__(self, ai_provider: AIProvider, threshold: float = 0.85):
        self.ai_provider = ai_provider
        self.threshold = threshold

    async def check_duplicate(
        self,
        new_title: str,
        new_description: str,
        existing_incidents: list[Incident],
    ) -> Optional[SimilarityResult]:
        """Check if new incident is a duplicate of any existing.

        Returns the most similar incident's similarity result if above threshold.
        """
        if not existing_incidents:
            return None

        new_text = f"{new_title} {new_description}"
        best_match: Optional[SimilarityResult] = None
        best_incident: Optional[Incident] = None

        for incident in existing_incidents:
            existing_text = f"{incident.title} {incident.description}"
            result = await self.ai_provider.calculate_similarity(
                new_text, existing_text, self.threshold
            )

            if result.is_duplicate:
                if best_match is None or result.score > best_match.score:
                    best_match = result
                    best_incident = incident

        return best_match