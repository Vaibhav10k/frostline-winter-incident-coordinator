"""Incident service - core business logic for Frostline."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from ..config import get_settings
from ..models.incident import (
    Incident,
    IncidentCreate,
    IncidentStatus,
    IncidentPriority,
    IncidentCategory,
)
from ..models.status import (
    StatusHistory,
    TransitionRequest,
    is_valid_transition,
)
from ..models.ai_extraction import AIExtractionResult
from ..persistence.base import IncidentRepository, StatusHistoryRepository
from ..providers.base import AIProvider
from .duplicate_service import DuplicateDetectionService
from .priority_service import PriorityService


class IncidentService:
    """Core service for incident management."""

    def __init__(
        self,
        incident_repo: IncidentRepository,
        history_repo: StatusHistoryRepository,
        ai_provider: AIProvider,
        duplicate_service: Optional[DuplicateDetectionService] = None,
        priority_service: Optional[PriorityService] = None,
    ):
        self.incident_repo = incident_repo
        self.history_repo = history_repo
        self.ai_provider = ai_provider
        self.duplicate_service = duplicate_service or DuplicateDetectionService(ai_provider)
        self.priority_service = priority_service or PriorityService()
        self.settings = get_settings()

    async def submit_incident(self, create_data: IncidentCreate) -> Incident:
        """Submit a new incident with AI extraction and duplicate detection."""
        # Extract structured data using AI
        ai_result: Optional[AIExtractionResult] = None
        if create_data.use_ai_extraction:
            ai_result = await self.ai_provider.extract_structured_data(
                create_data.raw_text,
                context={"reporter_name": create_data.reporter_name},
            )

        # Build incident from AI result or raw text
        if ai_result:
            incident_data = ai_result.structured_data.to_incident_fields()
            incident = Incident(
                **incident_data,
                reported_at=datetime.utcnow(),
                reporter_name=create_data.reporter_name,
                reporter_contact=create_data.reporter_contact,
                ai_extracted=True,
                ai_confidence=ai_result.confidence,
                ai_provider=ai_result.provider,
            )
        else:
            # Fallback: create from raw text directly
            incident = Incident(
                title=create_data.raw_text[:200],
                description=create_data.raw_text,
                location="Location not specified",
                reported_at=datetime.utcnow(),
                reporter_name=create_data.reporter_name,
                reporter_contact=create_data.reporter_contact,
                category=IncidentCategory.OTHER,
                ai_extracted=False,
                ai_confidence=0.0,
                ai_provider=self.settings.ai_provider,
            )

        # Calculate priority using new engine
        priority_explanation = self.priority_service.calculate_priority(
            incident=incident,
            ai_result=ai_result,
        )
        incident.priority_score = priority_explanation.score
        incident.priority = priority_explanation.priority
        incident.priority_reasons = priority_explanation.reasons

        # Check for duplicates
        recent_incidents, _ = await self.incident_repo.list(limit=100)
        duplicate_result = await self.duplicate_service.check_duplicate(
            incident.title, incident.description, recent_incidents
        )

        if duplicate_result and duplicate_result.is_duplicate:
            # Find the matching incident
            for existing in recent_incidents:
                existing_text = f"{existing.title} {existing.description}"
                new_text = f"{incident.title} {incident.description}"
                check = await self.ai_provider.calculate_similarity(
                    new_text, existing_text, self.settings.duplicate_threshold
                )
                if check.is_duplicate:
                    incident.duplicate_of = existing.id
                    incident.duplicate_group_id = existing.duplicate_group_id or existing.id
                    break

        # Save incident
        created_incident = await self.incident_repo.create(incident)

        # Create initial status history
        history = StatusHistory(
            incident_id=created_incident.id,
            from_status=None,
            to_status=IncidentStatus.SUBMITTED,
            changed_by="system",
            note="Incident submitted",
        )
        await self.history_repo.create(history)

        return created_incident

    async def get_incident(self, incident_id: UUID) -> Optional[Incident]:
        """Get incident by ID."""
        return await self.incident_repo.get_by_id(incident_id)

    async def list_incidents(
        self,
        status: Optional[list[IncidentStatus]] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "reported_at",
        sort_order: str = "desc",
    ) -> tuple[list[Incident], int]:
        """List incidents with filters."""
        return await self.incident_repo.list(
            status=status,
            category=category,
            priority=priority,
            from_date=from_date,
            to_date=to_date,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    async def update_incident(self, incident_id: UUID, update_data: dict) -> Optional[Incident]:
        """Update an incident (admin operation)."""
        incident = await self.incident_repo.get_by_id(incident_id)
        if not incident:
            return None

        # Apply updates from dict (flexible for various update types)
        if "title" in update_data:
            incident.title = update_data["title"]
        if "description" in update_data:
            incident.description = update_data["description"]
        if "location" in update_data:
            incident.location = update_data["location"]
        if "status" in update_data:
            incident.status = update_data["status"]
        if "priority" in update_data:
            incident.priority = update_data["priority"]
        if "category" in update_data:
            incident.category = update_data["category"]
        if "assigned_to" in update_data:
            incident.assigned_to = update_data["assigned_to"]
        if "priority_score" in update_data:
            incident.priority_score = update_data["priority_score"]
        if "priority_reasons" in update_data:
            incident.priority_reasons = update_data["priority_reasons"]
        if "resolution_note" in update_data:
            incident.resolution_note = update_data["resolution_note"]
        if "resolved_at" in update_data:
            incident.resolved_at = update_data["resolved_at"]

        incident.updated_at = datetime.utcnow()

        # Save updated incident
        updated = await self.incident_repo.update(incident)
        return updated

    async def transition_status(
        self, incident_id: UUID, transition: TransitionRequest
    ) -> Optional[Incident]:
        """Transition incident status with validation."""
        incident = await self.incident_repo.get_by_id(incident_id)
        if not incident:
            return None

        # Validate transition
        if not is_valid_transition(incident.status, transition.to_status):
            raise ValueError(
                f"Invalid transition from {incident.status.value} to {transition.to_status.value}"
            )

        old_status = incident.status
        incident.status = transition.to_status
        incident.updated_at = datetime.utcnow()

        if transition.to_status == IncidentStatus.RESOLVED:
            incident.resolved_at = datetime.utcnow()

        # Save
        updated = await self.incident_repo.update(incident)

        # Record history
        history = StatusHistory(
            incident_id=incident_id,
            from_status=old_status,
            to_status=transition.to_status,
            changed_by=transition.changed_by,
            note=transition.note,
        )
        await self.history_repo.create(history)

        return updated

    async def get_status_history(self, incident_id: UUID) -> list[StatusHistory]:
        """Get status history for an incident."""
        return await self.history_repo.get_by_incident_id(incident_id)