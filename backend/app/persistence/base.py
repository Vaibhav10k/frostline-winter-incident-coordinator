"""Base repository interfaces for Frostline persistence."""

from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from ..models.incident import Incident, IncidentStatus
from ..models.status import StatusHistory


class IncidentRepository(ABC):
    """Abstract interface for incident persistence."""

    @abstractmethod
    async def create(self, incident: Incident) -> Incident:
        """Create a new incident."""
        pass

    @abstractmethod
    async def get_by_id(self, incident_id: UUID) -> Optional[Incident]:
        """Get incident by ID."""
        pass

    @abstractmethod
    async def update(self, incident: Incident) -> Incident:
        """Update an existing incident."""
        pass

    @abstractmethod
    async def list(
        self,
        status: Optional[List[IncidentStatus]] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "reported_at",
        sort_order: str = "desc",
    ) -> tuple[List[Incident], int]:
        """List incidents with filters and pagination. Returns (incidents, total)."""
        pass

    @abstractmethod
    async def find_potential_duplicates(
        self, title: str, description: str, threshold: float = 0.85
    ) -> List[Incident]:
        """Find potential duplicate incidents based on similarity."""
        pass


class StatusHistoryRepository(ABC):
    """Abstract interface for status history persistence."""

    @abstractmethod
    async def create(self, history: StatusHistory) -> StatusHistory:
        """Create a new status history record."""
        pass

    @abstractmethod
    async def get_by_incident_id(self, incident_id: UUID) -> List[StatusHistory]:
        """Get all status history for an incident."""
        pass