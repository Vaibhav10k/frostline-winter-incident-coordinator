"""SQLite persistence implementation for local development.

Provides DynamoDB-compatible schema using SQLite for local development.
"""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import List, Optional
from uuid import UUID

from ..config import get_settings
from ..models.incident import Incident, IncidentStatus, IncidentPriority, IncidentCategory
from ..models.status import StatusHistory
from .base import IncidentRepository, StatusHistoryRepository


class SQLiteIncidentRepository(IncidentRepository):
    """SQLite implementation of incident repository."""

    def __init__(self, db_path: Optional[str] = None):
        settings = get_settings()
        self.db_path = db_path or settings.dynamodb_endpoint or "frostline_local.db"
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with self._get_conn() as conn:
            # Create tables if missing. Existing databases are migrated in place
            # (see _migrate_incidents_table) so stored incidents are preserved.
            conn.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    location TEXT NOT NULL,
                    reported_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    priority_score REAL NOT NULL,
                    reporter_name TEXT,
                    reporter_contact TEXT,
                    category TEXT NOT NULL,
                    ai_extracted INTEGER NOT NULL DEFAULT 0,
                    ai_confidence REAL NOT NULL DEFAULT 0.0,
                    ai_provider TEXT,
                    duplicate_of TEXT,
                    duplicate_group_id TEXT,
                    assigned_to TEXT,
                    priority_reasons TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    resolved_at TEXT,
                    resolution_note TEXT
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_status
                ON incidents(status)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_category
                ON incidents(category)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_reported_at
                ON incidents(reported_at)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_priority_score
                ON incidents(priority_score)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_duplicate_group
                ON incidents(duplicate_group_id)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS status_history (
                    id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    changed_by TEXT NOT NULL,
                    note TEXT,
                    changed_at TEXT NOT NULL,
                    FOREIGN KEY (incident_id) REFERENCES incidents(id)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_history_incident
                ON status_history(incident_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_history_changed_at
                ON status_history(changed_at)
            """)
            # Safe migration for existing frostline_local.db that lacks the column
            self._migrate_incidents_table(conn)
            conn.commit()

    def _migrate_incidents_table(self, conn: sqlite3.Connection) -> None:
        """Add priority_reasons column to existing incidents table if missing."""
        columns = [row["name"] for row in conn.execute("PRAGMA table_info(incidents)").fetchall()]
        if "priority_reasons" not in columns:
            conn.execute("ALTER TABLE incidents ADD COLUMN priority_reasons TEXT")

    @contextmanager
    def _get_conn(self):
        """Get database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _row_to_incident(self, row: sqlite3.Row) -> Incident:
        """Convert SQLite row to Incident."""
        priority_reasons_raw = row["priority_reasons"] if "priority_reasons" in row.keys() else None
        priority_reasons = json.loads(priority_reasons_raw) if priority_reasons_raw else []

        return Incident(
            id=UUID(row["id"]),
            title=row["title"],
            description=row["description"],
            location=row["location"],
            reported_at=datetime.fromisoformat(row["reported_at"]),
            status=IncidentStatus(row["status"]),
            priority=IncidentPriority(row["priority"]),
            priority_score=row["priority_score"],
            priority_reasons=priority_reasons,
            reporter_name=row["reporter_name"],
            reporter_contact=row["reporter_contact"],
            category=IncidentCategory(row["category"]),
            ai_extracted=bool(row["ai_extracted"]),
            ai_confidence=row["ai_confidence"],
            ai_provider=row["ai_provider"],
            duplicate_of=UUID(row["duplicate_of"]) if row["duplicate_of"] else None,
            duplicate_group_id=UUID(row["duplicate_group_id"]) if row["duplicate_group_id"] else None,
            assigned_to=row["assigned_to"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            resolved_at=datetime.fromisoformat(row["resolved_at"]) if row["resolved_at"] else None,
            resolution_note=row["resolution_note"],
        )

    async def create(self, incident: Incident) -> Incident:
        """Create a new incident."""
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO incidents (
                    id, title, description, location, reported_at,
                    status, priority, priority_score, reporter_name,
                    reporter_contact, category, ai_extracted, ai_confidence, ai_provider,
                    duplicate_of, duplicate_group_id, assigned_to, created_at, updated_at, resolved_at, resolution_note, priority_reasons
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(incident.id),
                incident.title,
                incident.description,
                incident.location,
                incident.reported_at.isoformat(),
                incident.status.value,
                incident.priority.value,
                incident.priority_score,
                incident.reporter_name,
                incident.reporter_contact,
                incident.category.value,
                int(incident.ai_extracted),
                incident.ai_confidence,
                incident.ai_provider,
                str(incident.duplicate_of) if incident.duplicate_of else None,
                str(incident.duplicate_group_id) if incident.duplicate_group_id else None,
                incident.assigned_to,
                incident.created_at.isoformat(),
                incident.updated_at.isoformat(),
                incident.resolved_at.isoformat() if incident.resolved_at else None,
                incident.resolution_note,
                json.dumps(incident.priority_reasons),
            ))
            conn.commit()
        return incident

    async def get_by_id(self, incident_id: UUID) -> Optional[Incident]:
        """Get incident by ID."""
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM incidents WHERE id = ?",
                (str(incident_id),)
            ).fetchone()
            if row:
                return self._row_to_incident(row)
        return None

    async def update(self, incident: Incident) -> Incident:
        """Update an existing incident."""
        incident.updated_at = datetime.utcnow()
        with self._get_conn() as conn:
            conn.execute("""
                UPDATE incidents SET
                    title = ?, description = ?, location = ?,
                    reported_at = ?, status = ?, priority = ?, priority_score = ?,
                    reporter_name = ?, reporter_contact = ?,
                    category = ?, ai_extracted = ?, ai_confidence = ?, ai_provider = ?,
                    duplicate_of = ?, duplicate_group_id = ?, assigned_to = ?, updated_at = ?, resolved_at = ?, resolution_note = ?, priority_reasons = ?
                WHERE id = ?
            """, (
                incident.title,
                incident.description,
                incident.location,
                incident.reported_at.isoformat(),
                incident.status.value,
                incident.priority.value,
                incident.priority_score,
                incident.reporter_name,
                incident.reporter_contact,
                incident.category.value,
                int(incident.ai_extracted),
                incident.ai_confidence,
                incident.ai_provider,
                str(incident.duplicate_of) if incident.duplicate_of else None,
                str(incident.duplicate_group_id) if incident.duplicate_group_id else None,
                incident.assigned_to,
                incident.updated_at.isoformat(),
                incident.resolved_at.isoformat() if incident.resolved_at else None,
                incident.resolution_note,
                json.dumps(incident.priority_reasons),
                str(incident.id),
            ))
            conn.commit()
        return incident

    async def list(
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
        """List incidents with filters and pagination."""
        # Validate sort_by
        valid_sort_fields = {"reported_at", "priority_score", "updated_at", "created_at"}
        if sort_by not in valid_sort_fields:
            sort_by = "reported_at"

        sort_order = sort_order.upper() if sort_order.upper() in ("ASC", "DESC") else "DESC"

        # Build WHERE clause
        conditions = []
        params = []

        if status:
            placeholders = ",".join("?" * len(status))
            conditions.append(f"status IN ({placeholders})")
            params.extend([s.value for s in status])

        if category:
            conditions.append("category = ?")
            params.append(category)

        if priority:
            conditions.append("priority = ?")
            params.append(priority)

        if from_date:
            conditions.append("reported_at >= ?")
            params.append(from_date)

        if to_date:
            conditions.append("reported_at <= ?")
            params.append(to_date)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        # Count total
        with self._get_conn() as conn:
            count_row = conn.execute(
                f"SELECT COUNT(*) as total FROM incidents {where_clause}",
                params
            ).fetchone()
            total = count_row["total"] if count_row else 0

            # Get paginated results
            query = f"""
                SELECT * FROM incidents {where_clause}
                ORDER BY {sort_by} {sort_order}
                LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])
            rows = conn.execute(query, params).fetchall()

        incidents = [self._row_to_incident(row) for row in rows]
        return incidents, total

    async def find_potential_duplicates(
        self, title: str, description: str, threshold: float = 0.85
    ) -> List[Incident]:
        """Find potential duplicates using simple text similarity.

        Note: For production, this should use the AI provider's similarity.
        This is a fallback for local development.
        """
        # Simple approach: get recent incidents and compare in Python
        # In production, use the AI provider's calculate_similarity
        with self._get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM incidents
                WHERE reported_at >= datetime('now', '-30 days')
                ORDER BY reported_at DESC
                LIMIT 100
            """).fetchall()

        # This is a placeholder - real similarity uses AI provider
        # For now, return empty list (handled by service layer)
        return []


class SQLiteStatusHistoryRepository(StatusHistoryRepository):
    """SQLite implementation of status history repository."""

    def __init__(self, db_path: Optional[str] = None):
        settings = get_settings()
        self.db_path = db_path or settings.dynamodb_endpoint or "frostline_local.db"
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS status_history (
                    id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    changed_by TEXT NOT NULL,
                    note TEXT,
                    changed_at TEXT NOT NULL,
                    FOREIGN KEY (incident_id) REFERENCES incidents(id)
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_history_incident
                ON status_history(incident_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_status_history_changed_at
                ON status_history(changed_at)
            """)
            conn.commit()

    @contextmanager
    def _get_conn(self):
        """Get database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _row_to_history(self, row: sqlite3.Row) -> StatusHistory:
        """Convert SQLite row to StatusHistory."""
        return StatusHistory(
            id=UUID(row["id"]),
            incident_id=UUID(row["incident_id"]),
            from_status=IncidentStatus(row["from_status"]) if row["from_status"] else None,
            to_status=IncidentStatus(row["to_status"]),
            changed_by=row["changed_by"],
            note=row["note"],
            changed_at=datetime.fromisoformat(row["changed_at"]),
        )

    async def create(self, history: StatusHistory) -> StatusHistory:
        """Create a new status history record."""
        with self._get_conn() as conn:
            conn.execute("""
                INSERT INTO status_history (
                    id, incident_id, from_status, to_status,
                    changed_by, note, changed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                str(history.id),
                str(history.incident_id),
                history.from_status.value if history.from_status else None,
                history.to_status.value,
                history.changed_by,
                history.note,
                history.changed_at.isoformat(),
            ))
            conn.commit()
        return history

    async def get_by_incident_id(self, incident_id: UUID) -> List[StatusHistory]:
        """Get all status history for an incident."""
        with self._get_conn() as conn:
            rows = conn.execute("""
                SELECT * FROM status_history
                WHERE incident_id = ?
                ORDER BY changed_at ASC
            """, (str(incident_id),)).fetchall()

        return [self._row_to_history(row) for row in rows]