"""Priority engine for Frostline incidents - deterministic and explainable."""

from dataclasses import dataclass
from typing import Optional

from .incident import IncidentCategory, IncidentPriority


@dataclass(frozen=True)
class PriorityFactors:
    """Individual factors contributing to priority score."""

    reported_severity: float  # 0-40
    affected_people: float  # 0-25
    location_sensitivity: float  # 0-20
    incident_duration: float  # 0-15

    def to_dict(self) -> dict[str, float]:
        """Convert to dictionary for explanation."""
        return {
            "reported_severity": self.reported_severity,
            "affected_people": self.affected_people,
            "location_sensitivity": self.location_sensitivity,
            "incident_duration": self.incident_duration,
        }


@dataclass(frozen=True)
class PriorityExplanation:
    """Complete explanation of priority calculation."""

    score: float
    priority: IncidentPriority
    factors: PriorityFactors
    reasons: list[str]

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "score": self.score,
            "priority": self.priority.value,
            "factors": self.factors.to_dict(),
            "reasons": self.reasons,
        }


class PriorityEngine:
    """Deterministic priority calculation engine.

    Scoring framework:
    | Factor | Maximum points |
    |--------|---------------:|
    | Reported severity | 40 |
    | Number of affected people | 25 |
    | Location sensitivity | 20 |
    | Incident duration | 15 |
    | Total | 100 |

    Priority thresholds:
    - Critical: 80-100
    - High: 60-79
    - Medium: 30-59
    - Low: 0-29
    """

    # Priority bands
    PRIORITY_BANDS = {
        IncidentPriority.CRITICAL: (80.0, 100.0),
        IncidentPriority.HIGH: (60.0, 79.99),
        IncidentPriority.MEDIUM: (30.0, 59.99),
        IncidentPriority.LOW: (0.0, 29.99),
    }

    def calculate_reported_severity(self, severity: Optional[str]) -> float:
        """Calculate reported severity score (0-40).

        Mapping:
        - critical: 40
        - high: 30
        - medium: 20
        - low: 10
        - None/missing: 10 (conservative default)
        """
        if not severity:
            return 10.0

        severity_lower = severity.lower()
        if severity_lower == "critical":
            return 40.0
        elif severity_lower == "high":
            return 30.0
        elif severity_lower == "medium":
            return 20.0
        elif severity_lower == "low":
            return 10.0
        return 10.0  # Conservative default for unknown

    def calculate_affected_people(self, affected_people: Optional[int]) -> float:
        """Calculate affected people score (0-25).

        Scoring:
        - 0 or None: 0
        - 1-5: 5
        - 6-20: 10
        - 21-50: 15
        - 51-100: 20
        - 101+: 25
        """
        if not affected_people or affected_people <= 0:
            return 0.0

        if affected_people <= 5:
            return 5.0
        elif affected_people <= 20:
            return 10.0
        elif affected_people <= 50:
            return 15.0
        elif affected_people <= 100:
            return 20.0
        return 25.0

    def calculate_location_sensitivity(self, location_sensitivity: Optional[str], category: IncidentCategory) -> float:
        """Calculate location sensitivity score (0-20).

        Uses explicit location_sensitivity from AI extraction if available,
        otherwise derives from category.
        """
        # If AI provided explicit sensitivity, use it
        if location_sensitivity:
            sensitivity_lower = location_sensitivity.lower()
            if sensitivity_lower in ("critical", "high"):
                return 20.0
            elif sensitivity_lower == "medium":
                return 10.0
            elif sensitivity_lower == "low":
                return 5.0

        # Derive from category as fallback
        category_scores = {
            IncidentCategory.ICE: 15.0,       # Slip hazard
            IncidentCategory.SNOW: 15.0,      # Accumulation hazard
            IncidentCategory.HEATING: 15.0,   # Indoor occupied spaces
            IncidentCategory.POWER: 20.0,     # Safety hazard
            IncidentCategory.ACCESSIBILITY: 15.0, # Mobility barrier
            IncidentCategory.OTHER: 5.0,
        }
        return category_scores.get(category, 5.0)

    def calculate_incident_duration(self, hours_since_report: float) -> float:
        """Calculate incident duration score (0-15).

        Longer duration = higher priority (escalation).
        - < 1 hour: 0
        - 1-4 hours: 3
        - 4-12 hours: 6
        - 12-24 hours: 10
        - 24-48 hours: 12
        - 48+ hours: 15
        """
        if hours_since_report < 1:
            return 0.0
        elif hours_since_report < 4:
            return 3.0
        elif hours_since_report < 12:
            return 6.0
        elif hours_since_report < 24:
            return 10.0
        elif hours_since_report < 48:
            return 12.0
        return 15.0

    def determine_priority(self, score: float) -> IncidentPriority:
        """Determine priority band from score."""
        for priority, (min_score, max_score) in self.PRIORITY_BANDS.items():
            if min_score <= score <= max_score:
                return priority
        return IncidentPriority.LOW

    def calculate(
        self,
        category: IncidentCategory,
        reported_severity: Optional[str] = None,
        affected_people: Optional[int] = None,
        location_sensitivity: Optional[str] = None,
        hours_since_report: float = 0.0,
    ) -> PriorityExplanation:
        """Calculate priority score and return full explanation."""
        severity_score = self.calculate_reported_severity(reported_severity)
        people_score = self.calculate_affected_people(affected_people)
        location_score = self.calculate_location_sensitivity(location_sensitivity, category)
        duration_score = self.calculate_incident_duration(hours_since_report)

        factors = PriorityFactors(
            reported_severity=severity_score,
            affected_people=people_score,
            location_sensitivity=location_score,
            incident_duration=duration_score,
        )

        # Sum of all factors (max 100)
        score = round(
            factors.reported_severity
            + factors.affected_people
            + factors.location_sensitivity
            + factors.incident_duration,
            2,
        )

        priority = self.determine_priority(score)

        # Generate human-readable reasons
        reasons = []
        if factors.reported_severity >= 30:
            reasons.append(f"High reported severity ({reported_severity or 'unknown'})")
        elif factors.reported_severity >= 20:
            reasons.append(f"Medium reported severity ({reported_severity or 'unknown'})")

        if factors.affected_people >= 15:
            reasons.append(f"Many people affected ({affected_people or 'unknown'} estimated)")
        elif factors.affected_people >= 5:
            reasons.append(f"Several people affected ({affected_people or 'unknown'} estimated)")

        if factors.location_sensitivity >= 15:
            reasons.append("Sensitive location (indoor occupied space or safety hazard)")
        elif factors.location_sensitivity >= 10:
            reasons.append("Moderately sensitive location")

        if factors.incident_duration >= 10:
            reasons.append(f"Incident ongoing for {hours_since_report:.1f} hours")
        elif factors.incident_duration >= 6:
            reasons.append(f"Incident ongoing for {hours_since_report:.1f} hours")

        if not reasons:
            reasons.append("Standard priority based on available information")

        return PriorityExplanation(
            score=score,
            priority=priority,
            factors=factors,
            reasons=reasons,
        )