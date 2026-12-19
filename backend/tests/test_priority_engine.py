"""Tests for Frostline priority engine."""

import pytest
from datetime import datetime, timedelta

from app.models.incident import IncidentCategory, IncidentPriority
from app.models.priority import PriorityEngine, PriorityExplanation


class TestPriorityEngine:
    """Tests for PriorityEngine calculation."""

    def setup_method(self):
        """Set up test engine."""
        self.engine = PriorityEngine()

    def test_priority_bands(self):
        """Test priority band thresholds."""
        assert self.engine.PRIORITY_BANDS[IncidentPriority.CRITICAL] == (80.0, 100.0)
        assert self.engine.PRIORITY_BANDS[IncidentPriority.HIGH] == (60.0, 79.99)
        assert self.engine.PRIORITY_BANDS[IncidentPriority.MEDIUM] == (30.0, 59.99)
        assert self.engine.PRIORITY_BANDS[IncidentPriority.LOW] == (0.0, 29.99)

    def test_reported_severity_scoring(self):
        """Test reported severity scoring (0-40)."""
        assert self.engine.calculate_reported_severity("critical") == 40.0
        assert self.engine.calculate_reported_severity("high") == 30.0
        assert self.engine.calculate_reported_severity("medium") == 20.0
        assert self.engine.calculate_reported_severity("low") == 10.0
        assert self.engine.calculate_reported_severity(None) == 10.0
        assert self.engine.calculate_reported_severity("") == 10.0
        assert self.engine.calculate_reported_severity("unknown") == 10.0  # Conservative default

    def test_affected_people_scoring(self):
        """Test affected people scoring (0-25)."""
        assert self.engine.calculate_affected_people(None) == 0.0
        assert self.engine.calculate_affected_people(0) == 0.0
        assert self.engine.calculate_affected_people(1) == 5.0
        assert self.engine.calculate_affected_people(5) == 5.0
        assert self.engine.calculate_affected_people(6) == 10.0
        assert self.engine.calculate_affected_people(20) == 10.0
        assert self.engine.calculate_affected_people(21) == 15.0
        assert self.engine.calculate_affected_people(50) == 15.0
        assert self.engine.calculate_affected_people(51) == 20.0
        assert self.engine.calculate_affected_people(100) == 20.0
        assert self.engine.calculate_affected_people(101) == 25.0
        assert self.engine.calculate_affected_people(1000) == 25.0

    def test_location_sensitivity_scoring(self):
        """Test location sensitivity scoring (0-20)."""
        # Explicit sensitivity from AI
        assert self.engine.calculate_location_sensitivity("high", IncidentCategory.OTHER) == 20.0
        assert self.engine.calculate_location_sensitivity("medium", IncidentCategory.OTHER) == 10.0
        assert self.engine.calculate_location_sensitivity("low", IncidentCategory.OTHER) == 5.0

        # Derived from category (canonical categories)
        assert self.engine.calculate_location_sensitivity(None, IncidentCategory.POWER) == 20.0
        assert self.engine.calculate_location_sensitivity(None, IncidentCategory.HEATING) == 15.0
        assert self.engine.calculate_location_sensitivity(None, IncidentCategory.ACCESSIBILITY) == 15.0
        assert self.engine.calculate_location_sensitivity(None, IncidentCategory.OTHER) == 5.0

    def test_incident_duration_scoring(self):
        """Test incident duration scoring (0-15)."""
        assert self.engine.calculate_incident_duration(0.5) == 0.0   # < 1 hour
        assert self.engine.calculate_incident_duration(2.0) == 3.0   # 1-4 hours
        assert self.engine.calculate_incident_duration(8.0) == 6.0   # 4-12 hours
        assert self.engine.calculate_incident_duration(18.0) == 10.0 # 12-24 hours
        assert self.engine.calculate_incident_duration(36.0) == 12.0 # 24-48 hours
        assert self.engine.calculate_incident_duration(72.0) == 15.0 # 48+ hours

    def test_priority_band_determination(self):
        """Test priority band determination."""
        assert self.engine.determine_priority(100.0) == IncidentPriority.CRITICAL
        assert self.engine.determine_priority(80.0) == IncidentPriority.CRITICAL
        assert self.engine.determine_priority(79.99) == IncidentPriority.HIGH
        assert self.engine.determine_priority(70.0) == IncidentPriority.HIGH
        assert self.engine.determine_priority(60.0) == IncidentPriority.HIGH
        assert self.engine.determine_priority(59.99) == IncidentPriority.MEDIUM
        assert self.engine.determine_priority(45.0) == IncidentPriority.MEDIUM
        assert self.engine.determine_priority(30.0) == IncidentPriority.MEDIUM
        assert self.engine.determine_priority(29.99) == IncidentPriority.LOW
        assert self.engine.determine_priority(15.0) == IncidentPriority.LOW
        assert self.engine.determine_priority(0.0) == IncidentPriority.LOW

    def test_full_calculation_critical(self):
        """Test full calculation for CRITICAL incident."""
        explanation = self.engine.calculate(
            category=IncidentCategory.POWER,
            reported_severity="critical",
            affected_people=100,
            location_sensitivity="high",
            hours_since_report=72.0,
        )

        assert explanation.priority == IncidentPriority.CRITICAL
        assert explanation.score == 95.0  # 40 + 20 + 20 + 15 (max affected_people is 20)
        assert explanation.factors.reported_severity == 40.0
        assert explanation.factors.affected_people == 20.0
        assert explanation.factors.location_sensitivity == 20.0
        assert explanation.factors.incident_duration == 15.0
        assert len(explanation.reasons) > 0

    def test_full_calculation_high(self):
        """Test full calculation for HIGH incident."""
        explanation = self.engine.calculate(
            category=IncidentCategory.HEATING,
            reported_severity="high",
            affected_people=20,
            location_sensitivity=None,  # Will derive from category
            hours_since_report=18.0,
        )

        assert explanation.priority == IncidentPriority.HIGH
        # 30 (high severity) + 10 (6-20 people) + 15 (heating category) + 10 (12-24 hours) = 65
        assert 60.0 <= explanation.score <= 79.99

    def test_full_calculation_medium(self):
        """Test full calculation for MEDIUM incident."""
        explanation = self.engine.calculate(
            category=IncidentCategory.HEATING,
            reported_severity="medium",
            affected_people=5,
            location_sensitivity=None,
            hours_since_report=8.0,
        )

        assert explanation.priority == IncidentPriority.MEDIUM
        # 20 (medium) + 5 (1-5 people) + 15 (water category) + 6 (4-12 hours) = 46
        assert 30.0 <= explanation.score <= 59.99

    def test_full_calculation_low(self):
        """Test full calculation for LOW incident."""
        explanation = self.engine.calculate(
            category=IncidentCategory.OTHER,
            reported_severity="low",
            affected_people=1,
            location_sensitivity=None,
            hours_since_report=0.5,
        )

        assert explanation.priority == IncidentPriority.LOW
        # 10 (low) + 5 (1 person) + 5 (other) + 0 (< 1 hour) = 20
        assert explanation.score < 30.0

    def test_boundary_scores(self):
        """Test boundary conditions for priority bands."""
        # Exactly at boundaries
        assert self.engine.determine_priority(80.0) == IncidentPriority.CRITICAL
        assert self.engine.determine_priority(79.99) == IncidentPriority.HIGH
        assert self.engine.determine_priority(60.0) == IncidentPriority.HIGH
        assert self.engine.determine_priority(59.99) == IncidentPriority.MEDIUM
        assert self.engine.determine_priority(30.0) == IncidentPriority.MEDIUM
        assert self.engine.determine_priority(29.99) == IncidentPriority.LOW

    def test_explanation_structure(self):
        """Test that explanation contains all required fields."""
        explanation = self.engine.calculate(
            category=IncidentCategory.HEATING,
            reported_severity="high",
            affected_people=15,
            location_sensitivity="medium",
            hours_since_report=12.0,
        )

        d = explanation.to_dict()
        assert "score" in d
        assert "priority" in d
        assert "factors" in d
        assert "reasons" in d
        assert d["priority"] in ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert isinstance(d["factors"], dict)
        assert len(d["factors"]) == 4
        assert isinstance(d["reasons"], list)
        assert len(d["reasons"]) > 0

    def test_deterministic_results(self):
        """Test that same inputs produce same outputs."""
        params = {
            "category": IncidentCategory.HEATING,
            "reported_severity": "high",
            "affected_people": 15,
            "location_sensitivity": "medium",
            "hours_since_report": 12.0,
        }

        result1 = self.engine.calculate(**params)
        result2 = self.engine.calculate(**params)

        assert result1.score == result2.score
        assert result1.priority == result2.priority
        assert result1.factors == result2.factors
        assert result1.reasons == result2.reasons

    def test_reasons_generation(self):
        """Test that human-readable reasons are generated."""
        # High severity
        exp = self.engine.calculate(
            category=IncidentCategory.OTHER,
            reported_severity="critical",
            affected_people=1,
            location_sensitivity="low",
            hours_since_report=0.5,
        )
        assert any("High reported severity" in r for r in exp.reasons)

        # Many people
        exp = self.engine.calculate(
            category=IncidentCategory.OTHER,
            reported_severity="low",
            affected_people=100,
            location_sensitivity="low",
            hours_since_report=0.5,
        )
        assert any("Many people affected" in r for r in exp.reasons)

        # Sensitive location
        exp = self.engine.calculate(
            category=IncidentCategory.POWER,
            reported_severity="low",
            affected_people=1,
            location_sensitivity="high",
            hours_since_report=0.5,
        )
        assert any("Sensitive location" in r for r in exp.reasons)

        # Long duration
        exp = self.engine.calculate(
            category=IncidentCategory.OTHER,
            reported_severity="low",
            affected_people=1,
            location_sensitivity="low",
            hours_since_report=72.0,
        )
        assert any("ongoing" in r.lower() for r in exp.reasons)