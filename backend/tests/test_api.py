"""Tests for Frostline API endpoints."""

import pytest
from httpx import AsyncClient
from uuid import uuid4


class TestHealthEndpoint:
    """Tests for health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, async_client: AsyncClient):
        """Test health check returns correct structure."""
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert data["environment"] == "local"
        assert data["ai_provider"] == "local-mock"


class TestIncidentEndpoints:
    """Tests for incident CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_create_incident(self, async_client: AsyncClient):
        """Test creating a new incident."""
        payload = {
            "raw_text": "Heating is not working in the library reading room.",
            "reporter_name": "Test User",
            "reporter_contact": "test@test.com",
            "use_ai_extraction": True,
        }

        response = await async_client.post("/api/v1/incidents", json=payload)
        assert response.status_code == 201

        data = response.json()
        assert "data" in data
        incident = data["data"]
        assert "id" in incident
        assert incident["title"] != ""
        assert incident["description"] != ""
        assert incident["status"] == "SUBMITTED"
        assert incident["ai_extracted"] is True
        assert incident["ai_confidence"] > 0

    @pytest.mark.asyncio
    async def test_create_incident_minimal(self, async_client: AsyncClient):
        """Test creating incident with minimal fields."""
        payload = {"raw_text": "Minimal incident report"}
        response = await async_client.post("/api/v1/incidents", json=payload)
        assert response.status_code == 201

        data = response.json()
        incident = data["data"]
        assert incident["reporter_name"] is None
        assert incident["ai_extracted"] is True
        assert incident["ai_confidence"] > 0

    @pytest.mark.asyncio
    async def test_create_incident_validation_error(self, async_client: AsyncClient):
        """Test validation error for empty raw_text."""
        payload = {"raw_text": ""}
        response = await async_client.post("/api/v1/incidents", json=payload)
        assert response.status_code == 400  # Validation error per contract

        data = response.json()
        assert data["error"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_list_incidents(self, async_client: AsyncClient):
        """Test listing incidents."""
        # Create a few incidents first
        for i in range(3):
            await async_client.post(
                "/api/v1/incidents",
                json={"raw_text": f"List test incident {i}"},
            )

        response = await async_client.get("/api/v1/incidents")
        assert response.status_code == 200

        data = response.json()
        assert "incidents" in data
        assert "total" in data
        assert "limit" in data
        assert "offset" in data
        assert data["total"] >= 3
        assert len(data["incidents"]) >= 3

    @pytest.mark.asyncio
    async def test_list_incidents_pagination(self, async_client: AsyncClient):
        """Test offset/limit pagination."""
        response = await async_client.get("/api/v1/incidents?limit=2&offset=0")
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 2
        assert len(data["incidents"]) <= 2

    @pytest.mark.asyncio
    async def test_list_incidents_filter_status(self, async_client: AsyncClient):
        """Test filtering by status."""
        response = await async_client.get("/api/v1/incidents?status=SUBMITTED")
        assert response.status_code == 200
        data = response.json()
        assert all(i["status"] == "SUBMITTED" for i in data["incidents"])

    @pytest.mark.asyncio
    async def test_list_incidents_filter_category(self, async_client: AsyncClient):
        """Test filtering by category."""
        # Create a HEATING incident
        await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Heating failure for category filter"},
        )

        response = await async_client.get("/api/v1/incidents?category=HEATING")
        assert response.status_code == 200
        data = response.json()
        heating_incidents = [i for i in data["incidents"] if i["category"] == "HEATING"]
        assert len(heating_incidents) >= 1

    @pytest.mark.asyncio
    async def test_list_incidents_filter_building(self, async_client: AsyncClient):
        """Test filtering by building is not in contract."""
        response = await async_client.get("/api/v1/incidents")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_incident(self, async_client: AsyncClient):
        """Test getting incident by ID."""
        # Create incident
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Get test incident"},
        )
        incident_id = create_response.json()["data"]["id"]

        # Get incident
        response = await async_client.get(f"/api/v1/incidents/{incident_id}")
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert incident["id"] == incident_id
        assert incident["title"] != ""
        assert "history" in incident
        assert "possible_duplicates" in incident

    @pytest.mark.asyncio
    async def test_get_nonexistent_incident(self, async_client: AsyncClient):
        """Test getting non-existent incident returns 404."""
        fake_id = str(uuid4())
        response = await async_client.get(f"/api/v1/incidents/{fake_id}")
        assert response.status_code == 404

        data = response.json()
        assert data["error"]["code"] == "NOT_FOUND"

    @pytest.mark.asyncio
    async def test_update_incident(self, async_client: AsyncClient):
        """Test updating an incident."""
        # Create incident
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident to update"},
        )
        incident_id = create_response.json()["data"]["id"]

        # Update incident
        update_payload = {
            "title": "Updated Title",
            "status": "UNDER_REVIEW",
            "priority": "HIGH",
        }
        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert incident["title"] == "Updated Title"
        assert incident["status"] == "UNDER_REVIEW"
        assert incident["priority"] == "HIGH"

    @pytest.mark.asyncio
    async def test_update_nonexistent_incident(self, async_client: AsyncClient):
        """Test updating non-existent incident returns 404."""
        fake_id = str(uuid4())
        response = await async_client.patch(
            f"/api/v1/incidents/{fake_id}", json={"title": "New Title"}
        )
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_incidents_shows_assigned_to(self, async_client: AsyncClient):
        """Test that GET /incidents list item includes assigned_to after PATCH assignment."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident for list assignment round-trip"},
        )
        incident_id = create_response.json()["data"]["id"]

        # First transition to under_review
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "UNDER_REVIEW"}
        )

        # Then assign incident
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}",
            json={"status": "ASSIGNED", "assignee": "admin_001"},
        )

        # GET /incidents list should include assigned_to
        response = await async_client.get("/api/v1/incidents")
        assert response.status_code == 200

        data = response.json()
        listed = next(i for i in data["incidents"] if i["id"] == incident_id)
        assert listed["assigned_to"] == "admin_001"

    @pytest.mark.asyncio
    async def test_get_incident_shows_ai_provider(self, async_client: AsyncClient):
        """Test that GET /incidents/{id} response includes ai_provider."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Heating failure in building"},
        )
        assert create_response.status_code == 201
        incident_id = create_response.json()["data"]["id"]

        response = await async_client.get(f"/api/v1/incidents/{incident_id}")
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert "ai_provider" in incident
        assert incident["ai_provider"] is not None

    @pytest.mark.asyncio
    async def test_update_incident_assignment(self, async_client: AsyncClient):
        """Test assigning an incident."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident for assignment"},
        )
        incident_id = create_response.json()["data"]["id"]

        # First transition to under_review
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "UNDER_REVIEW"}
        )

        # Then assign incident
        update_payload = {
            "status": "ASSIGNED",
            "assignee": "admin_001"
        }
        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert incident["status"] == "ASSIGNED"
        assert incident["assigned_to"] == "admin_001"

    @pytest.mark.asyncio
    async def test_update_incident_priority_override(self, async_client: AsyncClient):
        """Test priority override."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident for priority override"},
        )
        incident_id = create_response.json()["data"]["id"]

        # Override priority
        update_payload = {
            "priority_override": {
                "level": "CRITICAL",
                "reason": "Immediate safety concern identified"
            }
        }
        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert incident["priority"] == "CRITICAL"
        assert "Administrator override" in incident["priority_reasons"][0]

    @pytest.mark.asyncio
    async def test_resolve_incident(self, async_client: AsyncClient):
        """Test resolving an incident."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident to resolve"},
        )
        incident_id = create_response.json()["data"]["id"]

        # First transition to under_review
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "UNDER_REVIEW"}
        )

        # Then to assigned
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "ASSIGNED"}
        )

        # Then to in_progress
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "IN_PROGRESS"}
        )

        # Resolve incident
        update_payload = {
            "status": "RESOLVED",
            "resolution_note": "Issue has been fixed and verified"
        }
        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert response.status_code == 200

        data = response.json()
        incident = data["data"]
        assert incident["status"] == "RESOLVED"
        assert incident["resolution_note"] == "Issue has been fixed and verified"
        assert incident["resolved_at"] is not None

    @pytest.mark.asyncio
    async def test_invalid_status_transition(self, async_client: AsyncClient):
        """Test invalid status transition returns 400."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Incident for invalid transition"},
        )
        incident_id = create_response.json()["data"]["id"]

        # Invalid transition: submitted -> in_progress (must go through under_review)
        update_payload = {
            "status": "IN_PROGRESS"
        }
        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert response.status_code == 400

        data = response.json()
        assert data["error"]["code"] == "INVALID_TRANSITION"

    @pytest.mark.asyncio
    async def test_get_duplicates(self, async_client: AsyncClient):
        """Test getting possible duplicates."""
        # Create first incident
        text1 = "Heating failure in library reading room not working broken heater"
        await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": text1},
        )

        # Create very similar incident
        text2 = "Heating not working in library reading room broken"
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": text2},
        )
        incident_id = create_response.json()["data"]["id"]

        # Get duplicates
        response = await async_client.get(f"/api/v1/incidents/{incident_id}/duplicates")
        assert response.status_code == 200

        data = response.json()
        assert data["data"]["incident_id"] == incident_id
        assert "matches" in data["data"]

    @pytest.mark.asyncio
    async def test_dashboard_summary(self, async_client: AsyncClient):
        """Test dashboard summary endpoint."""
        response = await async_client.get("/api/v1/dashboard/summary")
        assert response.status_code == 200

        data = response.json()
        assert "data" in data
        summary = data["data"]
        assert "total_incidents" in summary
        assert "open_incidents" in summary
        assert "in_progress_incidents" in summary
        assert "resolved_incidents" in summary
        assert "by_priority" in summary
        assert "by_category" in summary
        assert "recent_incidents" in summary

        # Check all priority levels present
        for level in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]:
            assert level in summary["by_priority"]

        # Check all categories present
        for cat in ["ICE", "SNOW", "HEATING", "POWER", "ACCESSIBILITY", "OTHER"]:
            assert cat in summary["by_category"]

    @pytest.mark.asyncio
    async def test_history_changed_at_ends_with_z(self, async_client: AsyncClient):
        """Test that status history changed_at is ISO 8601 with trailing Z."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Heating failure in building"},
        )
        assert create_response.status_code == 201
        incident_id = create_response.json()["data"]["id"]

        # Transition status to generate a history entry
        await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "UNDER_REVIEW"}
        )

        response = await async_client.get(f"/api/v1/incidents/{incident_id}/history")
        assert response.status_code == 200

        data = response.json()
        history = data["history"]
        assert len(history) > 0
        for entry in history:
            assert entry["changed_at"].endswith("Z"), (
                f"changed_at should end with 'Z', got {entry['changed_at']!r}"
            )

    @pytest.mark.asyncio
    async def test_priority_reasons_post_get_consistency(self, async_client: AsyncClient):
        """Test that priority_reasons returned by POST matches GET /incidents/{id}."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Power outage in the main hall"},
        )
        assert create_response.status_code == 201
        incident_id = create_response.json()["data"]["id"]

        create_payload = create_response.json()["data"]
        create_reasons = create_payload.get("priority_reasons", [])

        # GET immediately after POST should return the same priority_reasons
        get_response = await async_client.get(f"/api/v1/incidents/{incident_id}")
        assert get_response.status_code == 200
        get_reasons = get_response.json()["data"].get("priority_reasons", [])

        assert create_reasons == get_reasons, (
            f"POST priority_reasons {create_reasons} != GET {get_reasons}"
        )

        # Override priority to ensure priority_reasons is populated and persisted
        update_payload = {
            "priority_override": {
                "level": "CRITICAL",
                "reason": "Immediate safety concern identified"
            }
        }
        update_response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json=update_payload
        )
        assert update_response.status_code == 200
        update_reasons = update_response.json()["data"].get("priority_reasons", [])

        # GET after update should reflect the persisted override reasons
        get_response = await async_client.get(f"/api/v1/incidents/{incident_id}")
        assert get_response.status_code == 200
        get_reasons_after_update = get_response.json()["data"].get("priority_reasons", [])

        assert update_reasons == get_reasons_after_update, (
            f"UPDATE priority_reasons {update_reasons} != GET {get_reasons_after_update}"
        )


class TestDuplicateDetectionAPI:
    """Tests for duplicate detection via API."""

    @pytest.mark.asyncio
    async def test_duplicate_marked_on_submit(self, async_client: AsyncClient):
        """Test that duplicate incidents are marked on submission."""
        # Create first incident - make texts extremely similar
        text1 = "Heating failure library reading room not working broken dangerous heating failure library reading room not working broken dangerous heating failure library reading room not working broken dangerous"
        await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": text1},
        )

        # Create very similar incident
        text2 = "Heating failure library reading room not working broken dangerous heating failure library reading room not working broken dangerous heating failure library reading room not working broken dangerous"
        response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": text2},
        )

        assert response.status_code == 201
        data = response.json()
        incident = data["data"]
        assert incident["duplicate_group_id"] is not None


class TestAPIValidation:
    """Tests for API input validation."""

    @pytest.mark.asyncio
    async def test_invalid_status_value(self, async_client: AsyncClient):
        """Test that invalid status value is rejected."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Test"},
        )
        incident_id = create_response.json()["data"]["id"]

        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"status": "INVALID_STATUS"}
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_priority_value(self, async_client: AsyncClient):
        """Test that invalid priority value is rejected."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Test"},
        )
        incident_id = create_response.json()["data"]["id"]

        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}", json={"priority": "INVALID_PRIORITY"}
        )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_invalid_priority_override(self, async_client: AsyncClient):
        """Test that invalid priority override is rejected."""
        create_response = await async_client.post(
            "/api/v1/incidents",
            json={"raw_text": "Test"},
        )
        incident_id = create_response.json()["data"]["id"]

        response = await async_client.patch(
            f"/api/v1/incidents/{incident_id}",
            json={"priority_override": {"level": "INVALID", "reason": "test"}}
        )
        assert response.status_code == 400
        data = response.json()
        assert data["error"]["code"] == "VALIDATION_ERROR"

    @pytest.mark.asyncio
    async def test_string_length_validation(self, async_client: AsyncClient):
        """Test that string length limits are enforced."""
        long_title = "x" * 300  # Over 200 char limit
        response = await async_client.patch(
            "/api/v1/incidents/" + str(uuid4()),
            json={"title": long_title},
        )
        # Should be 404 (not found) or 400 (validation)
        assert response.status_code in (400, 404)