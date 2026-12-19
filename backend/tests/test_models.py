"""Tests for Frostline data models."""

import pytest
from datetime import datetime
from uuid import uuid4

from app.models.incident import (
    Incident,
    IncidentCategory,
    IncidentPriority,
    IncidentStatus,
    IncidentCreate,
    IncidentUpdate,
)
from app.models.status import (
    StatusHistory,
    StatusTransition,
    is_valid_transition,
    get_valid_next_statuses,
    TransitionRequest,
)
from app.models.priority import PriorityEngine, PriorityFactors, PriorityExplanation
from app.models.ai_extraction import AIStructuredData, AIExtractionResult, SimilarityResult


class TestIncidentModel:
    """Tests for Incident model."""

    def test_incident_creation_minimal(self):
        """Test creating incident with minimal fields."""
        incident = Incident(
            title="Test Incident",
            description="Test description",
        )
        assert incident.title == "Test Incident"
        assert incident.status == IncidentStatus.SUBMITTED
        assert incident.priority == IncidentPriority.MEDIUM
        assert incident.id is not None
        assert incident.location == "Location not specified"

    def test_incident_creation_full(self):
        """Test creating incident with all fields."""
        incident_id = uuid4()
        now = datetime.utcnow()
        incident = Incident(
            id=incident_id,
            title="Full Incident",
            description="Full description",
            location="Library, Reading room",
            reported_at=now,
            status=IncidentStatus.UNDER_REVIEW,
            priority=IncidentPriority.HIGH,
            priority_score=75.5,
            priority_reasons=["High severity", "Occupied space"],
            reporter_name="Reporter",
            reporter_contact="contact@test.com",
            category=IncidentCategory.HEATING,
            ai_extracted=True,
            ai_confidence=0.95,
            ai_provider="local-mock",
            duplicate_of=uuid4(),
            duplicate_group_id=uuid4(),
            assigned_to="admin_001",
            created_at=now,
            updated_at=now,
            resolved_at=now,
        )
        assert incident.id == incident_id
        assert incident.status == IncidentStatus.UNDER_REVIEW
        assert incident.priority == IncidentPriority.HIGH
        assert incident.priority_score == 75.5
        assert incident.priority_reasons == ["High severity", "Occupied space"]
        assert incident.ai_extracted is True
        assert incident.ai_confidence == 0.95
        assert incident.ai_provider == "local-mock"
        assert incident.location == "Library, Reading room"

    def test_incident_string_stripping(self):
        """Test that string fields are stripped."""
        incident = Incident(
            title="  Trimmed Title  ",
            description="  Trimmed description  ",
        )
        assert incident.title == "Trimmed Title"
        assert incident.description == "Trimmed description"

    def test_incident_to_dynamodb_item(self):
        """Test conversion to DynamoDB item."""
        incident = Incident(
            title="Test",
            description="Desc",
            location="Building A, Room 101",
            category=IncidentCategory.HEATING,
        )
        item = incident.to_dynamodb_item()
        assert item["PK"]["S"] == f"INCIDENT#{incident.id}"
        assert item["SK"]["S"] == "META"
        assert item["title"]["S"] == "Test"
        assert item["category"]["S"] == "HEATING"
        assert item["GSI1PK"]["S"] == "STATUS#SUBMITTED"
        assert item["location"]["S"] == "Building A, Room 101"

    def test_incident_from_dynamodb_item(self):
        """Test creation from DynamoDB item."""
        item = {
            "id": {"S": str(uuid4())},
            "title": {"S": "From DB"},
            "description": {"S": "DB Description"},
            "location": {"S": "DB Building, DB Room"},
            "reported_at": {"S": datetime.utcnow().isoformat()},
            "status": {"S": "UNDER_REVIEW"},
            "priority": {"S": "HIGH"},
            "priority_score": {"N": "75.0"},
            "reporter_name": {"S": "DB Reporter"},
            "reporter_contact": {"NULL": True},
            "category": {"S": "HEATING"},
            "ai_extracted": {"BOOL": True},
            "ai_confidence": {"N": "0.88"},
            "ai_provider": {"S": "local-mock"},
            "duplicate_of": {"NULL": True},
            "duplicate_group_id": {"NULL": True},
            "assigned_to": {"NULL": True},
            "created_at": {"S": datetime.utcnow().isoformat()},
            "updated_at": {"S": datetime.utcnow().isoformat()},
            "resolved_at": {"NULL": True},
        }
        incident = Incident.from_dynamodb_item(item)
        assert incident.title == "From DB"
        assert incident.status == IncidentStatus.UNDER_REVIEW
        assert incident.priority == IncidentPriority.HIGH
        assert incident.priority_score == 75.0
        assert incident.category == IncidentCategory.HEATING
        assert incident.ai_extracted is True
        assert incident.ai_confidence == 0.88
        assert incident.ai_provider == "local-mock"
        assert incident.reporter_contact is None
        assert incident.location == "DB Building, DB Room"


class TestIncidentEnums:
    """Tests for incident enums."""

    def test_incident_category_values(self):
        assert IncidentCategory.ICE == "ICE"
        assert IncidentCategory.SNOW == "SNOW"
        assert IncidentCategory.HEATING == "HEATING"
        assert IncidentCategory.POWER == "POWER"
        assert IncidentCategory.ACCESSIBILITY == "ACCESSIBILITY"
        assert IncidentCategory.OTHER == "OTHER"

    def test_incident_priority_values(self):
        assert IncidentPriority.LOW == "LOW"
        assert IncidentPriority.MEDIUM == "MEDIUM"
        assert IncidentPriority.HIGH == "HIGH"
        assert IncidentPriority.CRITICAL == "CRITICAL"

    def test_incident_status_values(self):
        assert IncidentStatus.SUBMITTED == "SUBMITTED"
        assert IncidentStatus.UNDER_REVIEW == "UNDER_REVIEW"
        assert IncidentStatus.ASSIGNED == "ASSIGNED"
        assert IncidentStatus.IN_PROGRESS == "IN_PROGRESS"
        assert IncidentStatus.RESOLVED == "RESOLVED"
        assert IncidentStatus.CLOSED == "CLOSED"
        assert IncidentStatus.REJECTED == "REJECTED"


class TestIncidentCreateUpdate:
    """Tests for IncidentCreate and IncidentUpdate models."""

    def test_incident_create_valid(self):
        create = IncidentCreate(
            raw_text="Test incident report",
            use_ai_extraction=True,
        )
        assert create.raw_text == "Test incident report"
        assert create.use_ai_extraction is True

    def test_incident_create_minimal(self):
        create = IncidentCreate(raw_text="Minimal report")
        assert create.raw_text == "Minimal report"
        assert create.use_ai_extraction is True

    def test_incident_update_partial(self):
        update = IncidentUpdate(
            status=IncidentStatus.UNDER_REVIEW,
            priority=IncidentPriority.HIGH,
            assignee="admin_001",
        )
        assert update.status == IncidentStatus.UNDER_REVIEW
        assert update.priority == IncidentPriority.HIGH
        assert update.assignee == "admin_001"
        assert update.title is None


class TestStatusModel:
    """Tests for StatusHistory and transitions."""

    def test_status_history_creation(self):
        history = StatusHistory(
            incident_id=uuid4(),
            from_status=IncidentStatus.SUBMITTED,
            to_status=IncidentStatus.UNDER_REVIEW,
            changed_by="admin@test.com",
            note="Review started",
        )
        assert history.from_status == IncidentStatus.SUBMITTED
        assert history.to_status == IncidentStatus.UNDER_REVIEW
        assert history.changed_by == "admin@test.com"

    def test_status_history_initial_no_from(self):
        """Test initial status history has no from_status."""
        history = StatusHistory(
            incident_id=uuid4(),
            to_status=IncidentStatus.SUBMITTED,
            changed_by="system",
        )
        assert history.from_status is None
        assert history.to_status == IncidentStatus.SUBMITTED

    def test_valid_transitions(self):
        """Test valid status transitions per canonical contract."""
        assert is_valid_transition(IncidentStatus.SUBMITTED, IncidentStatus.UNDER_REVIEW)
        assert is_valid_transition(IncidentStatus.SUBMITTED, IncidentStatus.REJECTED)
        assert is_valid_transition(IncidentStatus.UNDER_REVIEW, IncidentStatus.IN_PROGRESS)
        assert is_valid_transition(IncidentStatus.UNDER_REVIEW, IncidentStatus.REJECTED)
        assert is_valid_transition(IncidentStatus.UNDER_REVIEW, IncidentStatus.SUBMITTED)
        assert is_valid_transition(IncidentStatus.IN_PROGRESS, IncidentStatus.RESOLVED)
        assert is_valid_transition(IncidentStatus.IN_PROGRESS, IncidentStatus.UNDER_REVIEW)
        assert is_valid_transition(IncidentStatus.RESOLVED, IncidentStatus.CLOSED)
        assert is_valid_transition(IncidentStatus.RESOLVED, IncidentStatus.IN_PROGRESS)
        assert is_valid_transition(IncidentStatus.REJECTED, IncidentStatus.SUBMITTED)

    def test_invalid_transitions(self):
        """Test invalid status transitions."""
        assert not is_valid_transition(IncidentStatus.SUBMITTED, IncidentStatus.IN_PROGRESS)
        assert not is_valid_transition(IncidentStatus.SUBMITTED, IncidentStatus.RESOLVED)
        assert not is_valid_transition(IncidentStatus.SUBMITTED, IncidentStatus.CLOSED)
        assert not is_valid_transition(IncidentStatus.RESOLVED, IncidentStatus.SUBMITTED)
        assert not is_valid_transition(IncidentStatus.CLOSED, IncidentStatus.SUBMITTED)
        assert not is_valid_transition(IncidentStatus.REJECTED, IncidentStatus.IN_PROGRESS)

    def test_get_valid_next_statuses(self):
        """Test getting valid next statuses."""
        next_statuses = get_valid_next_statuses(IncidentStatus.SUBMITTED)
        assert IncidentStatus.UNDER_REVIEW in next_statuses
        assert IncidentStatus.REJECTED in next_statuses
        assert len(next_statuses) == 2

        next_statuses = get_valid_next_statuses(IncidentStatus.UNDER_REVIEW)
        assert IncidentStatus.IN_PROGRESS in next_statuses
        assert IncidentStatus.REJECTED in next_statuses
        assert IncidentStatus.SUBMITTED in next_statuses
        assert IncidentStatus.ASSIGNED in next_statuses
        assert len(next_statuses) == 4

        next_statuses = get_valid_next_statuses(IncidentStatus.RESOLVED)
        assert IncidentStatus.CLOSED in next_statuses
        assert IncidentStatus.IN_PROGRESS in next_statuses
        assert len(next_statuses) == 2

    def test_status_transition_model(self):
        transition = TransitionRequest(
            to_status=IncidentStatus.UNDER_REVIEW,
            note="Starting review",
            changed_by="admin@test.com",
        )
        assert transition.to_status == IncidentStatus.UNDER_REVIEW
        assert transition.note == "Starting review"


class TestPriorityModel:
    """Tests for priority engine models."""

    def test_priority_factors(self):
        factors = PriorityFactors(
            reported_severity=40.0,
            affected_people=25.0,
            location_sensitivity=20.0,
            incident_duration=15.0,
        )
        d = factors.to_dict()
        assert d["reported_severity"] == 40.0
        assert d["affected_people"] == 25.0

    def test_priority_explanation(self):
        factors = PriorityFactors(
            reported_severity=40.0,
            affected_people=25.0,
            location_sensitivity=20.0,
            incident_duration=15.0,
        )
        explanation = PriorityExplanation(
            score=100.0,
            priority=IncidentPriority.CRITICAL,
            factors=factors,
            reasons=["High reported severity", "Many people affected"],
        )
        d = explanation.to_dict()
        assert d["score"] == 100.0
        assert d["priority"] == "CRITICAL"
        assert "factors" in d
        assert "reasons" in d


class TestAIExtractionModels:
    """Tests for AI extraction models."""

    def test_ai_structured_data(self):
        data = AIStructuredData(
            title="AI Title",
            description="AI Description",
            location="Building A, Room 101",
            category=IncidentCategory.HEATING,
            urgency_indicators=["emergency", "hazard"],
            affected_people_estimate=50,
            location_sensitivity="high",
            suggested_priority=IncidentPriority.HIGH,
        )
        fields = data.to_incident_fields()
        assert fields["title"] == "AI Title"
        assert fields["category"] == IncidentCategory.HEATING
        assert fields["location"] == "Building A, Room 101"

    def test_ai_extraction_result(self):
        data = AIStructuredData(
            title="Test",
            description="Desc",
            location="Building A, Room 101",
            category=IncidentCategory.HEATING,
            suggested_priority=IncidentPriority.MEDIUM,
        )
        result = AIExtractionResult(
            structured_data=data,
            confidence=0.92,
            provider="local-mock",
        )
        assert result.confidence == 0.92
        assert result.provider == "local-mock"

    def test_similarity_result(self):
        result = SimilarityResult(
            score=0.87,
            is_duplicate=True,
            threshold=0.85,
            provider="local-mock",
            reason="Similar description and category",
        )
        assert result.score == 0.87
        assert result.is_duplicate is True
        assert result.threshold == 0.85
        assert result.reason == "Similar description and category"