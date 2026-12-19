"""Priority calculation service for Frostline."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from ..models.incident import Incident, IncidentCategory, IncidentPriority
from ..models.priority import PriorityEngine, PriorityExplanation
from ..models.ai_extraction import AIExtractionResult


class PriorityService:
    """Service for calculating and managing incident priorities."""

    def __init__(self, engine: Optional[PriorityEngine] = None):
        self.engine = engine or PriorityEngine()

    def calculate_priority(
        self,
        incident: Incident,
        ai_result: Optional[AIExtractionResult] = None,
    ) -> PriorityExplanation:
        """Calculate priority for an incident using the new scoring framework."""
        # Extract severity from AI result if available
        severity = None
        affected_people = None
        location_sensitivity = None

        if ai_result and ai_result.structured_data:
            # AI might provide severity in urgency_indicators or we derive from them
            urgency = ai_result.structured_data.urgency_indicators
            if "critical" in urgency or "emergency" in urgency:
                severity = "critical"
            elif "high" in urgency or "urgent" in urgency:
                severity = "high"
            elif "medium" in urgency:
                severity = "medium"
            else:
                severity = "low"

            affected_people = ai_result.structured_data.affected_people_estimate
            location_sensitivity = ai_result.structured_data.location_sensitivity

        # Calculate hours since report
        hours_since_report = (datetime.utcnow() - incident.reported_at).total_seconds() / 3600

        return self.engine.calculate(
            category=incident.category,
            reported_severity=severity,
            affected_people=affected_people,
            location_sensitivity=location_sensitivity,
            hours_since_report=hours_since_report,
        )

    def apply_priority(self, incident: Incident, explanation: PriorityExplanation) -> Incident:
        """Apply priority calculation to an incident."""
        incident.priority_score = explanation.score
        incident.priority = explanation.priority
        incident.priority_reasons = explanation.reasons
        incident.updated_at = datetime.utcnow()
        return incident