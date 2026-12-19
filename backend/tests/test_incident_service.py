"""Tests for Frostline incident service."""

import pytest
from datetime import datetime
from uuid import uuid4

from app.models.incident import (
    Incident,
    IncidentCreate,
    IncidentStatus,
    IncidentPriority,
    IncidentCategory,
)
from app.models.status import StatusHistory, TransitionRequest
from app.models.ai_extraction import AIExtractionResult, AIStructuredData
from app.providers.local_mock import LocalMockProvider
from app.services.incident_service import IncidentService
from app.services.duplicate_service import DuplicateDetectionService
from app.services.priority_service import PriorityService
from app.persistence.sqlite import SQLiteIncidentRepository, SQLiteStatusHistoryRepository


class TestIncidentService:
    """Tests for IncidentService."""

    @pytest.fixture
    def temp_db(self, tmp_path):
        return str(tmp_path / "test.db")

    @pytest.fixture
    def incident_repo(self, temp_db):
        return SQLiteIncidentRepository(db_path=temp_db)

    @pytest.fixture
    def history_repo(self, temp_db):
        return SQLiteStatusHistoryRepository(db_path=temp_db)

    @pytest.fixture
    def ai_provider(self):
        return LocalMockProvider()

    @pytest.fixture
    def duplicate_service(self, ai_provider):
        return DuplicateDetectionService(ai_provider=ai_provider, threshold=0.85)

    @pytest.fixture
    def priority_service(self):
        return PriorityService()

    @pytest.fixture
    def incident_service(
        self, incident_repo, history_repo, ai_provider, duplicate_service, priority_service
    ):
        return IncidentService(
            incident_repo=incident_repo,
            history_repo=history_repo,
            ai_provider=ai_provider,
            duplicate_service=duplicate_service,
            priority_service=priority_service,
        )

    @pytest.mark.asyncio
    async def test_submit_incident_with_ai(self, incident_service: IncidentService):
        """Test submitting incident with AI extraction."""
        create_data = IncidentCreate(
            raw_text="Heating is not working in the library reading room. The building is Library and room is Reading room.",
            use_ai_extraction=True,
        )

        incident = await incident_service.submit_incident(create_data)

        assert incident is not None
        assert incident.title != ""
        assert incident.description != ""
        # Location is extracted by AI, not from the input location field
        assert incident.category == IncidentCategory.HEATING
        assert incident.ai_extracted is True
        assert incident.ai_confidence > 0.0
        assert incident.status == IncidentStatus.SUBMITTED
        assert incident.priority in [
            IncidentPriority.LOW,
            IncidentPriority.MEDIUM,
            IncidentPriority.HIGH,
            IncidentPriority.CRITICAL,
        ]
        assert len(incident.priority_reasons) > 0

    @pytest.mark.asyncio
    async def test_submit_incident_without_ai(self, incident_service: IncidentService):
        """Test submitting incident without AI extraction."""
        create_data = IncidentCreate(
            raw_text="Simple report without AI",
            use_ai_extraction=False,
        )

        incident = await incident_service.submit_incident(create_data)

        assert incident is not None
        assert incident.ai_extracted is False
        assert incident.ai_confidence == 0.0
        assert incident.title == "Simple report without AI"

    @pytest.mark.asyncio
    async def test_get_incident(self, incident_service: IncidentService):
        """Test getting incident by ID."""
        create_data = IncidentCreate(
            raw_text="Heating failure for get test",
        )
        created = await incident_service.submit_incident(create_data)

        retrieved = await incident_service.get_incident(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.title == created.title

    @pytest.mark.asyncio
    async def test_get_nonexistent_incident(self, incident_service: IncidentService):
        """Test getting non-existent incident returns None."""
        result = await incident_service.get_incident(uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_list_incidents(self, incident_service: IncidentService):
        """Test listing incidents."""
        # Create a few incidents
        for i in range(3):
            await incident_service.submit_incident(
                IncidentCreate(raw_text=f"Incident {i}")
            )

        incidents, total = await incident_service.list_incidents(limit=10)

        assert total >= 3
        assert len(incidents) >= 3

    @pytest.mark.asyncio
    async def test_list_incidents_with_filters(self, incident_service: IncidentService):
        """Test listing incidents with filters."""
        # Create HEATING incident
        await incident_service.submit_incident(
            IncidentCreate(raw_text="Heating failure")
        )
        # Create WATER incident
        await incident_service.submit_incident(
            IncidentCreate(raw_text="Water leak")
        )

        # Filter by category
        incidents, total = await incident_service.list_incidents(category="HEATING")
        assert total >= 1
        assert all(i.category == IncidentCategory.HEATING for i in incidents)

    @pytest.mark.asyncio
    async def test_update_incident(self, incident_service: IncidentService):
        """Test updating incident."""
        create_data = IncidentCreate(
            raw_text="Original incident for update",
        )
        created = await incident_service.submit_incident(create_data)

        from app.models.incident import IncidentUpdate
        update_data = IncidentUpdate(
            title="Updated Title",
            status=IncidentStatus.UNDER_REVIEW,
            priority=IncidentPriority.HIGH,
        )

        updated = await incident_service.update_incident(created.id, update_data.model_dump(exclude_unset=True))

        assert updated is not None
        assert updated.title == "Updated Title"
        assert updated.status == IncidentStatus.UNDER_REVIEW
        assert updated.priority == IncidentPriority.HIGH

    @pytest.mark.asyncio
    async def test_update_nonexistent_incident(self, incident_service: IncidentService):
        """Test updating non-existent incident returns None."""
        from app.models.incident import IncidentUpdate
        result = await incident_service.update_incident(uuid4(), IncidentUpdate(title="New Title").model_dump())
        assert result is None

    @pytest.mark.asyncio
    async def test_transition_status_valid(self, incident_service: IncidentService):
        """Test valid status transition."""
        create_data = IncidentCreate(
            raw_text="Incident for transition",
        )
        created = await incident_service.submit_incident(create_data)

        from app.models.status import TransitionRequest
        transition = TransitionRequest(
            to_status=IncidentStatus.UNDER_REVIEW,
            note="Starting review",
            changed_by="admin@test.com",
        )

        updated = await incident_service.transition_status(created.id, transition)

        assert updated is not None
        assert updated.status == IncidentStatus.UNDER_REVIEW

    @pytest.mark.asyncio
    async def test_transition_status_invalid(self, incident_service: IncidentService):
        """Test invalid status transition raises error."""
        create_data = IncidentCreate(
            raw_text="Incident for invalid transition",
        )
        created = await incident_service.submit_incident(create_data)

        from app.models.status import TransitionRequest
        # SUBMITTED -> IN_PROGRESS is invalid (must go through UNDER_REVIEW)
        transition = TransitionRequest(
            to_status=IncidentStatus.IN_PROGRESS,
            note="Invalid skip",
            changed_by="admin@test.com",
        )

        with pytest.raises(ValueError, match="Invalid transition"):
            await incident_service.transition_status(created.id, transition)

    @pytest.mark.asyncio
    async def test_status_history_recorded(self, incident_service: IncidentService):
        """Test that status transitions are recorded in history."""
        create_data = IncidentCreate(
            raw_text="Incident for history",
        )
        created = await incident_service.submit_incident(create_data)

        # Initial history should exist
        history = await incident_service.get_status_history(created.id)
        assert len(history) == 1
        assert history[0].to_status == IncidentStatus.SUBMITTED
        assert history[0].from_status is None

        # Transition
        from app.models.status import TransitionRequest
        transition = TransitionRequest(
            to_status=IncidentStatus.UNDER_REVIEW,
            note="Review started",
            changed_by="admin@test.com",
        )
        await incident_service.transition_status(created.id, transition)

        # Check history updated
        history = await incident_service.get_status_history(created.id)
        assert len(history) == 2
        assert history[1].from_status == IncidentStatus.SUBMITTED
        assert history[1].to_status == IncidentStatus.UNDER_REVIEW
        assert history[1].changed_by == "admin@test.com"
        assert history[1].note == "Review started"

    @pytest.mark.asyncio
    async def test_duplicate_detection_marks_duplicate(
        self, incident_service: IncidentService
    ):
        """Test that duplicate incidents are marked."""
        # Create first incident
        create1 = IncidentCreate(
            raw_text="Heating failure library reading room broken dangerous",
        )
        incident1 = await incident_service.submit_incident(create1)

        # Create very similar incident (same keywords, high Jaccard similarity)
        create2 = IncidentCreate(
            raw_text="Heating failure library reading room broken",
        )
        incident2 = await incident_service.submit_incident(create2)

        # Second should be marked as duplicate of first
        assert incident2.duplicate_of == incident1.id

    @pytest.mark.asyncio
    async def test_priority_calculation_applied(self, incident_service: IncidentService):
        """Test that priority is calculated and applied on submit."""
        create_data = IncidentCreate(
            raw_text="Critical ice emergency on main campus walkway multiple injuries reported",
            reporter_name="Priority Tester",
            reporter_contact="priority@test.com",
        )
        incident = await incident_service.submit_incident(create_data)

        assert incident.priority_score > 0
        assert incident.priority in [
            IncidentPriority.LOW,
            IncidentPriority.MEDIUM,
            IncidentPriority.HIGH,
            IncidentPriority.CRITICAL,
        ]


class TestIncidentServiceEdgeCases:
    """Edge case tests for IncidentService."""

    @pytest.fixture
    def temp_db(self, tmp_path):
        return str(tmp_path / "test_edge.db")

    @pytest.fixture
    def incident_repo(self, temp_db):
        return SQLiteIncidentRepository(db_path=temp_db)

    @pytest.fixture
    def history_repo(self, temp_db):
        return SQLiteStatusHistoryRepository(db_path=temp_db)

    @pytest.fixture
    def ai_provider(self):
        return LocalMockProvider()

    @pytest.fixture
    def duplicate_service(self, ai_provider):
        return DuplicateDetectionService(ai_provider=ai_provider, threshold=0.85)

    @pytest.fixture
    def priority_service(self):
        return PriorityService()

    @pytest.fixture
    def incident_service(
        self, incident_repo, history_repo, ai_provider, duplicate_service, priority_service
    ):
        return IncidentService(
            incident_repo=incident_repo,
            history_repo=history_repo,
            ai_provider=ai_provider,
            duplicate_service=duplicate_service,
            priority_service=priority_service,
        )

    @pytest.mark.asyncio
    async def test_very_long_description(self, incident_service: IncidentService):
        """Test handling of very long description (10000 char limit)."""
        long_text = "Heating failure in building. " * 200  # ~5000 chars, under 10000 limit
        create_data = IncidentCreate(raw_text=long_text)
        incident = await incident_service.submit_incident(create_data)
        assert incident is not None
        assert len(incident.description) <= 5000  # Truncated to max

    @pytest.mark.asyncio
    async def test_special_characters_in_text(self, incident_service: IncidentService):
        """Test handling of special characters."""
        create_data = IncidentCreate(
            raw_text="Heating failure! @#$%^&*()_+{}|:<>?~`",
        )
        incident = await incident_service.submit_incident(create_data)
        assert incident is not None