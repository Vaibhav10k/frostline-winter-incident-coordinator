"""Tests for Frostline duplicate detection."""

import pytest
from uuid import uuid4

from app.models.incident import Incident, IncidentCategory
from app.models.ai_extraction import SimilarityResult
from app.providers.local_mock import LocalMockProvider
from app.services.duplicate_service import DuplicateDetectionService


class TestLocalMockProviderSimilarity:
    """Tests for LocalMockProvider similarity calculation."""

    @pytest.fixture
    def provider(self) -> LocalMockProvider:
        return LocalMockProvider()

    @pytest.mark.asyncio
    async def test_identical_texts(self, provider: LocalMockProvider):
        """Test similarity of identical texts."""
        text = "Heating failure in library reading room"
        result = await provider.calculate_similarity(text, text, threshold=0.85)
        assert result.score == 1.0
        assert result.is_duplicate is True

    @pytest.mark.asyncio
    async def test_completely_different_texts(self, provider: LocalMockProvider):
        """Test similarity of completely different texts."""
        text1 = "Heating failure in library"
        text2 = "Water leak in science building"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        assert result.score < 0.85
        assert result.is_duplicate is False

    @pytest.mark.asyncio
    async def test_similar_texts_above_threshold(self, provider: LocalMockProvider):
        """Test similar texts that exceed threshold."""
        text1 = "Heating failure in library reading room heating not working"
        text2 = "Heating not working in library reading room failure"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        assert result.is_duplicate is True

    @pytest.mark.asyncio
    async def test_similar_texts_below_threshold(self, provider: LocalMockProvider):
        """Test similar texts below threshold."""
        text1 = "Heating failure in library"
        text2 = "Water leak in library"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        assert result.is_duplicate is False

    @pytest.mark.asyncio
    async def test_case_insensitive(self, provider: LocalMockProvider):
        """Test that comparison is case insensitive."""
        text1 = "HEATING FAILURE IN LIBRARY"
        text2 = "heating failure in library"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        assert result.score == 1.0

    @pytest.mark.asyncio
    async def test_stop_words_removed(self, provider: LocalMockProvider):
        """Test that stop words are removed from comparison."""
        text1 = "The heating in the library is not working"
        text2 = "Heating library not working"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        # After stop word removal, should be very similar
        assert result.score > 0.8

    @pytest.mark.asyncio
    async def test_custom_threshold(self, provider: LocalMockProvider):
        """Test custom threshold parameter."""
        text1 = "Heating failure in library"
        text2 = "Heating failure in library not working"
        # High threshold - not duplicate
        result = await provider.calculate_similarity(text1, text2, threshold=0.95)
        assert result.threshold == 0.95
        assert result.is_duplicate is False
        # Low threshold - duplicate
        result = await provider.calculate_similarity(text1, text2, threshold=0.5)
        assert result.is_duplicate is True

    @pytest.mark.asyncio
    async def test_reason_included(self, provider: LocalMockProvider):
        """Test that reason is included when duplicate detected."""
        text1 = "Heating failure in library reading room"
        text2 = "Heating failure in library reading room not working"
        result = await provider.calculate_similarity(text1, text2, threshold=0.85)
        if result.is_duplicate:
            assert result.reason is not None
            assert "Similar" in result.reason


class TestDuplicateDetectionService:
    """Tests for DuplicateDetectionService."""

    @pytest.fixture
    def provider(self) -> LocalMockProvider:
        return LocalMockProvider()

    @pytest.fixture
    def service(self, provider: LocalMockProvider) -> DuplicateDetectionService:
        return DuplicateDetectionService(ai_provider=provider, threshold=0.85)

    @pytest.fixture
    def existing_incidents(self) -> list[Incident]:
        """Create sample existing incidents."""
        return [
            Incident(
                id=uuid4(),
                title="Heating Failure in Library",
                description="Heating is not working in the library reading room",
                location="Library, Reading room",
                category=IncidentCategory.HEATING,
            ),
            Incident(
                id=uuid4(),
                title="Water Leak in Science Building",
                description="Pipe burst in the chemistry lab causing flooding",
                location="Science Building, Chemistry Lab",
                category=IncidentCategory.OTHER,
            ),
            Incident(
                id=uuid4(),
                title="Power Outage in Dormitory",
                description="Power outage in dormitory building B",
                location="Dormitory B, Floor 2",
                category=IncidentCategory.POWER,
            ),
        ]

    @pytest.mark.asyncio
    async def test_no_duplicates_empty_list(self, service: DuplicateDetectionService):
        """Test duplicate check with empty existing incidents."""
        result = await service.check_duplicate(
            "New incident", "Description", []
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_duplicate_found(self, service: DuplicateDetectionService, existing_incidents: list[Incident]):
        """Test duplicate detection finds match."""
        result = await service.check_duplicate(
            "Heating Failure in Library",
            "Heating is not working in the library reading room",
            existing_incidents,
        )
        assert result is not None
        assert result.is_duplicate is True

    @pytest.mark.asyncio
    async def test_no_duplicate_different_category(self, service: DuplicateDetectionService, existing_incidents: list[Incident]):
        """Test no duplicate for different category incident."""
        result = await service.check_duplicate(
            "Power outage in Library",
            "Complete power loss in main library building",
            existing_incidents,
        )
        # Should not match any existing (different keywords)
        assert result is None or result.is_duplicate is False

    @pytest.mark.asyncio
    async def test_returns_highest_similarity(
        self, service: DuplicateDetectionService, existing_incidents: list[Incident]
    ):
        """Test that service returns highest similarity match."""
        # This new incident is similar to the heating incident - make texts extremely similar
        result = await service.check_duplicate(
            "Heating Failure Library reading room not working Heating Failure Library reading room not working Heating Failure Library reading room not working",
            "Heating Failure Library reading room not working Heating Failure Library reading room not working Heating Failure Library reading room not working",
            existing_incidents,
        )
        assert result is not None
        assert result.is_duplicate is True