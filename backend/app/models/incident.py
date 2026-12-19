"""Incident data model for Frostline."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class IncidentCategory(str, Enum):
    """Categories of winter incidents - canonical values."""

    ICE = "ICE"
    SNOW = "SNOW"
    HEATING = "HEATING"
    POWER = "POWER"
    ACCESSIBILITY = "ACCESSIBILITY"
    OTHER = "OTHER"


class IncidentPriority(str, Enum):
    """Priority levels for incidents - canonical values."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatus(str, Enum):
    """Status states for incident lifecycle - canonical values."""

    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"
    REJECTED = "REJECTED"


class Incident(BaseModel):
    """Core incident entity."""

    id: UUID = Field(default_factory=uuid4)
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=5000)
    location: str = Field(default="Location not specified", min_length=1, max_length=500)
    reported_at: datetime = Field(default_factory=datetime.utcnow)
    status: IncidentStatus = Field(default=IncidentStatus.SUBMITTED)
    priority: IncidentPriority = Field(default=IncidentPriority.MEDIUM)
    priority_score: float = Field(default=0.0, ge=0.0, le=100.0)
    priority_reasons: list[str] = Field(default_factory=list)
    reporter_name: Optional[str] = Field(default=None, max_length=100)
    reporter_contact: Optional[str] = Field(default=None, max_length=200)
    category: IncidentCategory = Field(default=IncidentCategory.OTHER)
    ai_extracted: bool = Field(default=False)
    ai_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    ai_provider: Optional[str] = Field(default=None, max_length=50)
    duplicate_of: Optional[UUID] = Field(default=None)
    duplicate_group_id: Optional[UUID] = Field(default=None)
    assigned_to: Optional[str] = Field(default=None, max_length=100)
    resolved_at: Optional[datetime] = Field(default=None)
    resolution_note: Optional[str] = Field(default=None, max_length=2000)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("title", "description", "location", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        """Strip whitespace from string fields."""
        if isinstance(v, str):
            return v.strip()
        return v

    def to_dynamodb_item(self) -> dict:
        """Convert to DynamoDB item format."""
        return {
            "PK": {"S": f"INCIDENT#{self.id}"},
            "SK": {"S": "META"},
            "GSI1PK": {"S": f"STATUS#{self.status.value}"},
            "GSI1SK": {"S": self.reported_at.isoformat()},
            "GSI2PK": {"S": f"CATEGORY#{self.category.value}"},
            "GSI2SK": {"S": f"{self.priority_score:06.2f}"},
            "id": {"S": str(self.id)},
            "title": {"S": self.title},
            "description": {"S": self.description},
            "location": {"S": self.location},
            "reported_at": {"S": self.reported_at.isoformat()},
            "status": {"S": self.status.value},
            "priority": {"S": self.priority.value},
            "priority_score": {"N": str(self.priority_score)},
            "priority_reasons": {"SS": self.priority_reasons} if self.priority_reasons else {"NULL": True},
            "reporter_name": {"S": self.reporter_name} if self.reporter_name else {"NULL": True},
            "reporter_contact": {"S": self.reporter_contact} if self.reporter_contact else {"NULL": True},
            "category": {"S": self.category.value},
            "ai_extracted": {"BOOL": self.ai_extracted},
            "ai_confidence": {"N": str(self.ai_confidence)},
            "ai_provider": {"S": self.ai_provider} if self.ai_provider else {"NULL": True},
            "duplicate_of": {"S": str(self.duplicate_of)} if self.duplicate_of else {"NULL": True},
            "duplicate_group_id": {"S": str(self.duplicate_group_id)} if self.duplicate_group_id else {"NULL": True},
            "assigned_to": {"S": self.assigned_to} if self.assigned_to else {"NULL": True},
            "resolved_at": {"S": self.resolved_at.isoformat()} if self.resolved_at else {"NULL": True},
            "resolution_note": {"S": self.resolution_note} if self.resolution_note else {"NULL": True},
            "created_at": {"S": self.created_at.isoformat()},
            "updated_at": {"S": self.updated_at.isoformat()},
        }

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> "Incident":
        """Create Incident from DynamoDB item."""
        def get_s(key: str) -> Optional[str]:
            val = item.get(key, {})
            if val.get("NULL"):
                return None
            return val.get("S")

        def get_n(key: str) -> Optional[float]:
            val = item.get(key, {})
            if val.get("NULL"):
                return None
            return float(val.get("N", 0))

        def get_b(key: str) -> bool:
            return item.get(key, {}).get("BOOL", False)

        def get_ss(key: str) -> list[str]:
            val = item.get(key, {})
            if val.get("NULL"):
                return []
            return val.get("SS", [])

        location = get_s("location") or ""

        return cls(
            id=UUID(get_s("id")),
            title=get_s("title") or "",
            description=get_s("description") or "",
            location=get_s("location") or "",
            reported_at=datetime.fromisoformat(get_s("reported_at") or datetime.utcnow().isoformat()),
            status=IncidentStatus(get_s("status") or "SUBMITTED"),
            priority=IncidentPriority(get_s("priority") or "MEDIUM"),
            priority_score=get_n("priority_score") or 0.0,
            priority_reasons=get_ss("priority_reasons"),
            reporter_name=get_s("reporter_name"),
            reporter_contact=get_s("reporter_contact"),
            category=IncidentCategory(get_s("category") or "OTHER"),
            ai_extracted=get_b("ai_extracted"),
            ai_confidence=get_n("ai_confidence") or 0.0,
            ai_provider=get_s("ai_provider"),
            duplicate_of=UUID(get_s("duplicate_of")) if get_s("duplicate_of") else None,
            duplicate_group_id=UUID(get_s("duplicate_group_id")) if get_s("duplicate_group_id") else None,
            assigned_to=get_s("assigned_to"),
            resolved_at=datetime.fromisoformat(get_s("resolved_at")) if get_s("resolved_at") else None,
            resolution_note=get_s("resolution_note"),
            created_at=datetime.fromisoformat(get_s("created_at") or datetime.utcnow().isoformat()),
            updated_at=datetime.fromisoformat(get_s("updated_at") or datetime.utcnow().isoformat()),
        )


class IncidentCreate(BaseModel):
    """Input model for creating an incident."""

    raw_text: str = Field(..., min_length=1, max_length=10000)
    reporter_name: Optional[str] = Field(default=None, max_length=100)
    reporter_contact: Optional[str] = Field(default=None, max_length=200)
    use_ai_extraction: bool = Field(default=True)

    @field_validator("raw_text", "reporter_name", "reporter_contact", mode="before")
    @classmethod
    def strip_strings(cls, v: Optional[str]) -> Optional[str]:
        if isinstance(v, str):
            return v.strip()
        return v


class IncidentUpdate(BaseModel):
    """Input model for admin updates to an incident."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=1, max_length=5000)
    location: Optional[str] = Field(default=None, min_length=1, max_length=500)
    status: Optional[IncidentStatus] = None
    priority: Optional[IncidentPriority] = None
    category: Optional[IncidentCategory] = None
    assignee: Optional[str] = Field(default=None, max_length=100)
    admin_notes: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("title", "description", "location", "assignee", "admin_notes", mode="before")
    @classmethod
    def strip_strings(cls, v: Optional[str]) -> Optional[str]:
        if isinstance(v, str):
            return v.strip()
        return v


class IncidentListResponse(BaseModel):
    """Response model for listing incidents."""

    incidents: list[Incident]
    total: int
    limit: int
    offset: int