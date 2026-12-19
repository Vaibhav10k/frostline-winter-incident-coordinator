"""Status history and transitions for Frostline incidents."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from .incident import IncidentStatus


class StatusTransition(BaseModel):
    """Represents a valid status transition."""

    from_status: IncidentStatus
    to_status: IncidentStatus


# Valid status transitions per canonical contract
VALID_TRANSITIONS: list[StatusTransition] = [
    StatusTransition(from_status=IncidentStatus.SUBMITTED, to_status=IncidentStatus.UNDER_REVIEW),
    StatusTransition(from_status=IncidentStatus.SUBMITTED, to_status=IncidentStatus.REJECTED),
    StatusTransition(from_status=IncidentStatus.UNDER_REVIEW, to_status=IncidentStatus.IN_PROGRESS),
    StatusTransition(from_status=IncidentStatus.UNDER_REVIEW, to_status=IncidentStatus.REJECTED),
    StatusTransition(from_status=IncidentStatus.UNDER_REVIEW, to_status=IncidentStatus.SUBMITTED),
    StatusTransition(from_status=IncidentStatus.UNDER_REVIEW, to_status=IncidentStatus.ASSIGNED),
    StatusTransition(from_status=IncidentStatus.ASSIGNED, to_status=IncidentStatus.IN_PROGRESS),
    StatusTransition(from_status=IncidentStatus.IN_PROGRESS, to_status=IncidentStatus.RESOLVED),
    StatusTransition(from_status=IncidentStatus.IN_PROGRESS, to_status=IncidentStatus.UNDER_REVIEW),
    StatusTransition(from_status=IncidentStatus.RESOLVED, to_status=IncidentStatus.CLOSED),
    StatusTransition(from_status=IncidentStatus.RESOLVED, to_status=IncidentStatus.IN_PROGRESS),
    StatusTransition(from_status=IncidentStatus.REJECTED, to_status=IncidentStatus.SUBMITTED),
]


def is_valid_transition(from_status: IncidentStatus, to_status: IncidentStatus) -> bool:
    """Check if a status transition is valid."""
    return any(
        t.from_status == from_status and t.to_status == to_status for t in VALID_TRANSITIONS
    )


def get_valid_next_statuses(status: IncidentStatus) -> list[IncidentStatus]:
    """Get list of valid next statuses from current status."""
    return [t.to_status for t in VALID_TRANSITIONS if t.from_status == status]


class StatusHistory(BaseModel):
    """Record of a status change for an incident."""

    id: UUID = Field(default_factory=uuid4)
    incident_id: UUID
    from_status: Optional[IncidentStatus] = None
    to_status: IncidentStatus
    changed_by: str = Field(..., min_length=1, max_length=100)
    note: Optional[str] = Field(default=None, max_length=1000)
    changed_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dynamodb_item(self) -> dict:
        """Convert to DynamoDB item format."""
        return {
            "PK": {"S": f"INCIDENT#{self.incident_id}"},
            "SK": {"S": f"HISTORY#{self.changed_at.isoformat()}#{self.id}"},
            "id": {"S": str(self.id)},
            "incident_id": {"S": str(self.incident_id)},
            "from_status": {"S": self.from_status.value} if self.from_status else {"NULL": True},
            "to_status": {"S": self.to_status.value},
            "changed_by": {"S": self.changed_by},
            "note": {"S": self.note} if self.note else {"NULL": True},
            "changed_at": {"S": self.changed_at.isoformat()},
        }

    @classmethod
    def from_dynamodb_item(cls, item: dict) -> "StatusHistory":
        """Create StatusHistory from DynamoDB item."""
        def get_s(key: str) -> Optional[str]:
            val = item.get(key, {})
            if val.get("NULL"):
                return None
            return val.get("S")

        return cls(
            id=UUID(get_s("id")),
            incident_id=UUID(get_s("incident_id")),
            from_status=IncidentStatus(get_s("from_status")) if get_s("from_status") else None,
            to_status=IncidentStatus(get_s("to_status")),
            changed_by=get_s("changed_by") or "",
            note=get_s("note"),
            changed_at=datetime.fromisoformat(get_s("changed_at") or datetime.utcnow().isoformat()),
        )


class TransitionRequest(BaseModel):
    """Request model for status transition."""

    to_status: IncidentStatus
    note: Optional[str] = Field(default=None, max_length=1000)
    changed_by: str = Field(..., min_length=1, max_length=100)