"""API request/response schemas for Frostline."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from ..models.incident import IncidentCategory, IncidentPriority, IncidentStatus


class IncidentCreateRequest(BaseModel):
    """Request to create a new incident."""

    raw_text: str = Field(..., min_length=1, max_length=10000)
    reporter_name: Optional[str] = Field(default=None, max_length=100)
    reporter_contact: Optional[str] = Field(default=None, max_length=200)
    use_ai_extraction: bool = Field(default=True)


class IncidentUpdateRequest(BaseModel):
    """Request to update an incident (admin)."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=1, max_length=5000)
    location: Optional[str] = Field(default=None, min_length=1, max_length=500)
    status: Optional[IncidentStatus] = None
    priority: Optional[IncidentPriority] = None
    category: Optional[IncidentCategory] = None
    assignee: Optional[str] = Field(default=None, max_length=100)
    admin_notes: Optional[str] = Field(default=None, max_length=2000)
    priority_override: Optional[dict] = Field(default=None)
    resolution_note: Optional[str] = Field(default=None, max_length=2000)


class IncidentResponse(BaseModel):
    """Incident response model."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str
    location: str
    reported_at: datetime
    status: IncidentStatus
    priority: IncidentPriority
    priority_score: float
    reporter_name: Optional[str] = None
    reporter_contact: Optional[str] = None
    category: IncidentCategory
    ai_extracted: bool
    ai_confidence: float
    ai_provider: Optional[str] = None
    assigned_to: Optional[str] = None
    duplicate_of: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


class IncidentListResponse(BaseModel):
    """Paginated incident list response."""

    incidents: list[IncidentResponse]
    total: int
    limit: int
    offset: int


class StatusHistoryResponse(BaseModel):
    """Status history response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    from_status: Optional[IncidentStatus] = None
    to_status: IncidentStatus
    changed_by: str
    note: Optional[str] = None
    changed_at: datetime


class StatusHistoryListResponse(BaseModel):
    """Status history list response."""

    history: list[StatusHistoryResponse]
    total: int


class StatusTransitionRequest(BaseModel):
    """Request to transition incident status."""

    to_status: IncidentStatus
    note: Optional[str] = Field(default=None, max_length=1000)
    changed_by: str = Field(..., min_length=1, max_length=100)


class DuplicateMatch(BaseModel):
    """Duplicate match item."""

    incident_id: str
    title: str
    similarity_score: float
    reason: str
    status: IncidentStatus


class DuplicatesResponse(BaseModel):
    """Duplicates endpoint response."""

    data: dict


class DashboardSummaryResponse(BaseModel):
    """Dashboard summary response."""

    data: dict


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    environment: str
    ai_provider: str


class ErrorResponse(BaseModel):
    """Error response."""

    error: "ErrorDetail"


class ErrorDetail(BaseModel):
    """Error detail."""

    code: str
    message: str
    details: dict = Field(default_factory=dict)