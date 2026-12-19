"""AI extraction models for Frostline."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field

from .incident import IncidentCategory, IncidentPriority


class AIStructuredData(BaseModel):
    """Structured data extracted from raw incident text by AI."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=5000)
    location: str = Field(..., min_length=1, max_length=500)
    category: IncidentCategory
    urgency_indicators: list[str] = Field(default_factory=list)
    affected_people_estimate: Optional[int] = Field(default=None, ge=0)
    location_sensitivity: Optional[str] = Field(default=None, max_length=200)
    suggested_priority: IncidentPriority

    def to_incident_fields(self) -> dict:
        """Convert to fields for Incident creation."""
        return {
            "title": self.title,
            "description": self.description,
            "location": self.location,
            "category": self.category,
        }


class AIExtractionResult(BaseModel):
    """Result of AI extraction including confidence."""

    structured_data: AIStructuredData
    confidence: float = Field(..., ge=0.0, le=1.0)
    provider: str
    raw_response: Optional[str] = None


class SimilarityResult(BaseModel):
    """Result of similarity comparison between two texts."""

    score: float = Field(..., ge=0.0, le=1.0)
    is_duplicate: bool
    threshold: float
    provider: str
    reason: Optional[str] = None