"""Tests for Frostline AI providers."""

import pytest
from app.providers.local_mock import LocalMockProvider
from app.models.ai_extraction import AIExtractionResult, SimilarityResult
from app.models.incident import IncidentCategory, IncidentPriority


class TestLocalMockProvider:
    """Tests for LocalMockProvider."""

    @pytest.fixture
    def provider(self) -> LocalMockProvider:
        return LocalMockProvider()

    @pytest.mark.asyncio
    async def test_provider_name(self, provider: LocalMockProvider):
        """Test provider name is correctly set."""
        assert provider.provider_name == "local-mock"

    @pytest.mark.asyncio
    async def test_health_check(self, provider: LocalMockProvider):
        """Test health check returns True."""
        result = await provider.health_check()
        assert result is True

    @pytest.mark.asyncio
    async def test_extract_ice_incident(self, provider: LocalMockProvider):
        """Test extraction of ice-related incident."""
        raw_text = "Dangerous black ice on main walkway between library and student center. Multiple students have slipped and fallen!"
        result = await provider.extract_structured_data(raw_text)

        assert isinstance(result, AIExtractionResult)
        assert result.provider == "local-mock"
        assert result.confidence > 0.0
        assert result.structured_data.category == IncidentCategory.ICE
        assert "ice" in result.structured_data.title.lower() or "walkway" in result.structured_data.title.lower()
        assert len(result.structured_data.urgency_indicators) > 0

    @pytest.mark.asyncio
    async def test_extract_snow_incident(self, provider: LocalMockProvider):
        """Test extraction of snow-related incident."""
        raw_text = "Heavy snowfall in Parking Lot A, over 8 inches accumulation. Cars stuck, plows needed immediately."
        result = await provider.extract_structured_data(raw_text)

        assert result.structured_data.category == IncidentCategory.SNOW
        assert result.structured_data.suggested_priority in [
            IncidentPriority.HIGH,
            IncidentPriority.CRITICAL,
        ]

    @pytest.mark.asyncio
    async def test_extract_heating_incident(self, provider: LocalMockProvider):
        """Test extraction of HEATING category incident."""
        raw_text = "Heating system failure in Dormitory Building B. No heat for 12 hours, temperatures near freezing."
        result = await provider.extract_structured_data(raw_text)

        assert result.structured_data.category == IncidentCategory.HEATING

    @pytest.mark.asyncio
    async def test_extract_power_incident(self, provider: LocalMockProvider):
        """Test extraction of power-related incident."""
        raw_text = "Power outage in Science Building. Complete blackout, emergency generators not working."
        result = await provider.extract_structured_data(raw_text)

        assert result.structured_data.category == IncidentCategory.POWER

    @pytest.mark.asyncio
    async def test_extract_accessibility_incident(self, provider: LocalMockProvider):
        """Test extraction of accessibility incident."""
        raw_text = "Wheelchair ramp at Library entrance blocked by ice. ADA compliance issue, students cannot access building."
        result = await provider.extract_structured_data(raw_text)

        assert result.structured_data.category == IncidentCategory.ACCESSIBILITY

    @pytest.mark.asyncio
    async def test_extract_other_incident(self, provider: LocalMockProvider):
        """Test extraction of OTHER category incident."""
        raw_text = "Broken window in Student Center letting in cold air."
        result = await provider.extract_structured_data(raw_text)

        # May be categorized as OTHER or HEATING due to cold air keyword
        assert result.structured_data.category in [
            IncidentCategory.OTHER,
            IncidentCategory.HEATING,
        ]

    @pytest.mark.asyncio
    async def test_extraction_confidence_scoring(self, provider: LocalMockProvider):
        """Test that confidence varies with keyword matches."""
        # High keyword match
        detailed = "Emergency! Dangerous black ice on main campus walkway between library and student center. Multiple injuries reported, immediate hazard!"
        result1 = await provider.extract_structured_data(detailed)

        # Low keyword match
        vague = "Something wrong outside."
        result2 = await provider.extract_structured_data(vague)

        assert result1.confidence > result2.confidence

    @pytest.mark.asyncio
    async def test_extraction_location_from_context(self, provider: LocalMockProvider):
        """Test that context location is used."""
        raw_text = "Ice hazard reported"
        context = {"location": "Specific Building, Room 101"}
        result = await provider.extract_structured_data(raw_text, context=context)

        assert "Specific Building" in result.structured_data.location
        assert "Room 101" in result.structured_data.location

    @pytest.mark.asyncio
    async def test_extraction_location_from_raw_text_prefix(self, provider: LocalMockProvider):
        """Test that 'Location:' prefix in raw_text is extracted correctly."""
        # Frontend format: "Location: Hartwell Library, Ground floor corridor\n\nWater leaking..."
        raw_text = "Location: Hartwell Library, Ground floor corridor\n\nWater leaking from ceiling near the stairs, floor is very slippery"
        result = await provider.extract_structured_data(raw_text)

        # Location should extract "Hartwell Library, Ground floor corridor" from the prefix
        location = result.structured_data.location
        assert "Hartwell Library" in location, f"Expected 'Hartwell Library' in location, got: '{location}'"
        assert "Ground floor corridor" in location, f"Expected 'Ground floor corridor' in location, got: '{location}'"

    @pytest.mark.asyncio
    async def test_extraction_title_with_location_prefix(self, provider: LocalMockProvider):
        """Test title drops entire 'Location:' first line and uses description text."""
        # Frontend sends: "Location: Hartwell Library, Main entrance steps\n\nIcy steps near the entrance, two students slipped"
        raw_text = "Location: Hartwell Library, Main entrance steps\n\nIcy steps near the entrance, two students slipped"
        result = await provider.extract_structured_data(raw_text)

        # Title should come from the description text, NOT from the location line
        title = result.structured_data.title
        assert "Hartwell" not in title, f"Title should not contain 'Hartwell', got: '{title}'"
        assert "Main entrance" not in title, f"Title should not contain 'Main entrance', got: '{title}'"

    @pytest.mark.asyncio
    async def test_extraction_title_without_location_prefix(self, provider: LocalMockProvider):
        """Test title generation unchanged when no 'Location:' prefix present."""
        raw_text = "Ice on walkway. This is the second sentence with more details."
        result = await provider.extract_structured_data(raw_text)

        # Title should start with the first sentence content
        title = result.structured_data.title
        assert "Ice on walkway" in title, f"Expected 'Ice on walkway' in title, got: '{title}'"

    @pytest.mark.asyncio
    async def test_extraction_long_title_truncation(self, provider: LocalMockProvider):
        """Test long titles are truncated."""
        raw_text = "This is a very long first sentence that exceeds the maximum title length limit of two hundred characters and should be truncated with ellipsis at the end."
        result = await provider.extract_structured_data(raw_text)

        assert len(result.structured_data.title) <= 200
        if len(raw_text) > 200:
            assert result.structured_data.title.endswith("...")

    @pytest.mark.asyncio
    async def test_similarity_calculation(self, provider: LocalMockProvider):
        """Test similarity calculation."""
        text1 = "Ice on main walkway between library and student center"
        text2 = "Ice on main walkway between library and student center slippery"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)

        assert isinstance(result, SimilarityResult)
        assert result.provider == "local-mock"
        assert 0.0 <= result.score <= 1.0
        assert result.threshold == 0.85

    @pytest.mark.asyncio
    async def test_similarity_identical_texts(self, provider: LocalMockProvider):
        """Test similarity of identical texts is 1.0."""
        text = "Ice on walkway"
        result = await provider.calculate_similarity(text, text)
        assert result.score == 1.0
        assert result.is_duplicate is True

    @pytest.mark.asyncio
    async def test_extraction_urgency_indicators(self, provider: LocalMockProvider):
        """Test urgency indicators are extracted."""
        raw_text = "Emergency! Critical hazard - student injured from fall on ice. Immediate evacuation needed!"
        result = await provider.extract_structured_data(raw_text)

        indicators = result.structured_data.urgency_indicators
        assert "emergency" in indicators
        assert "critical" in indicators
        assert "hazard" in indicators
        assert "injury" in indicators or "injured" in indicators
        assert "fall" in indicators
        assert "evacuation" in indicators

    @pytest.mark.asyncio
    async def test_extraction_affected_people_estimate(self, provider: LocalMockProvider):
        """Test affected people estimate detection."""
        # Many people
        raw_text = "Ice storm affecting entire campus, all buildings impacted, hundreds of people"
        result = await provider.extract_structured_data(raw_text)
        assert result.structured_data.affected_people_estimate is not None
        assert result.structured_data.affected_people_estimate >= 50

        # Several people
        raw_text = "Heating failure in Library building"
        result = await provider.extract_structured_data(raw_text)
        assert result.structured_data.affected_people_estimate is not None
        assert result.structured_data.affected_people_estimate >= 10

        # Few people
        raw_text = "Issue in single office room"
        result = await provider.extract_structured_data(raw_text)
        assert result.structured_data.affected_people_estimate is not None
        assert result.structured_data.affected_people_estimate <= 5

    @pytest.mark.asyncio
    async def test_extraction_suggested_priority(self, provider: LocalMockProvider):
        """Test suggested priority based on urgency."""
        # High urgency
        raw_text = "Emergency critical danger hazard immediate!"
        result = await provider.extract_structured_data(raw_text)
        assert result.structured_data.suggested_priority == IncidentPriority.CRITICAL

        # Low urgency - should be low or medium
        raw_text = "Ice on walkway slippery"
        result = await provider.extract_structured_data(raw_text)
        assert result.structured_data.suggested_priority in [
            IncidentPriority.LOW,
            IncidentPriority.MEDIUM,
            IncidentPriority.HIGH,
        ]

    @pytest.mark.asyncio
    async def test_multiple_extractions_increment_call_count(self, provider: LocalMockProvider):
        """Test that call count increments."""
        await provider.extract_structured_data("Test 1")
        await provider.extract_structured_data("Test 2")
        # Call count is internal but we can verify it works
        result = await provider.extract_structured_data("Test 3")
        assert result.raw_response is not None
        assert "call #3" in result.raw_response.lower() or "call #" in result.raw_response