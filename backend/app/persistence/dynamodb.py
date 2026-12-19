"""DynamoDB persistence implementation for production."""

import os
from typing import List, Optional
from uuid import UUID

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.config import Config

from ..config import get_settings
from ..models.incident import Incident, IncidentStatus, IncidentPriority, IncidentCategory
from ..models.status import StatusHistory
from .base import IncidentRepository, StatusHistoryRepository


class DynamoDBIncidentRepository(IncidentRepository):
    """DynamoDB implementation of incident repository."""

    def __init__(self):
        settings = get_settings()
        self.table_name = settings.incidents_table
        self.history_table_name = settings.history_table
        self.region = settings.aws_region
        self.endpoint = settings.dynamodb_endpoint

        # Configure client
        config = Config(
            region_name=self.region,
            retries={"max_attempts": 3, "mode": "adaptive"},
        )

        if self.endpoint:
            self.client = boto3.client(
                "dynamodb",
                endpoint_url=self.endpoint,
                config=config,
            )
            self.resource = boto3.resource(
                "dynamodb",
                endpoint_url=self.endpoint,
                config=config,
            )
        else:
            self.client = boto3.client("dynamodb", config=config)
            self.resource = boto3.resource("dynamodb", config=config)

        self.table = self.resource.Table(self.table_name)

    async def create(self, incident: Incident) -> Incident:
        """Create a new incident."""
        item = incident.to_dynamodb_item()
        self.table.put_item(Item=item)
        return incident

    async def get_by_id(self, incident_id: UUID) -> Optional[Incident]:
        """Get incident by ID."""
        response = self.table.get_item(Key={"PK": f"INCIDENT#{incident_id}", "SK": "META"})
        item = response.get("Item")
        if item:
            return Incident.from_dynamodb_item(item)
        return None

    async def update(self, incident: Incident) -> Incident:
        """Update an existing incident."""
        incident.updated_at = incident.updated_at  # Will be set by caller
        item = incident.to_dynamodb_item()
        self.table.put_item(Item=item)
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
    ) -> tuple[List[Incident], int]:
        """List incidents with filters and pagination."""
        # Use GSI1 for status-based queries
        if status and len(status) == 1:
            # Query by status
            status_val = status[0].value
            response = self.table.query(
                IndexName="GSI1",
                KeyConditionExpression=Key("GSI1PK").eq(f"STATUS#{status_val}"),
                ScanIndexForward=(sort_order == "asc"),
                Limit=limit + offset,  # Fetch extra for offset
            )
            items = response.get("Items", [])
            total = len(items)  # Approximate
            items = items[offset:offset + limit]
        else:
            # Scan with filters (less efficient, but flexible)
            filter_expr = None
            conditions = []

            if status:
                status_vals = [s.value for s in status]
                conditions.append(Attr("status").is_in(*status_vals))

            if category:
                conditions.append(Attr("category").eq(category))

            if priority:
                conditions.append(Attr("priority").eq(priority))

            if from_date:
                conditions.append(Attr("reported_at").gte(from_date))

            if to_date:
                conditions.append(Attr("reported_at").lte(to_date))

            if conditions:
                filter_expr = conditions[0]
                for cond in conditions[1:]:
                    filter_expr = filter_expr & cond

            scan_kwargs = {"Limit": limit + offset}
            if filter_expr:
                scan_kwargs["FilterExpression"] = filter_expr

            response = self.table.scan(**scan_kwargs)
            items = response.get("Items", [])
            total = response.get("Count", len(items))
            items = items[offset:offset + limit]

        incidents = [Incident.from_dynamodb_item(item) for item in items]

        # Sort in memory if needed (DynamoDB only sorts by index key)
        if sort_by != "reported_at":
            reverse = sort_order == "desc"
            incidents.sort(key=lambda x: getattr(x, sort_by), reverse=reverse)

        return incidents, total

    async def find_potential_duplicates(
        self, title: str, description: str, threshold: float = 0.85
    ) -> List[Incident]:
        """Find potential duplicates.

        Note: Real similarity should use AI provider. This scans recent incidents.
        """
        from datetime import datetime, timedelta

        cutoff = (datetime.utcnow() - timedelta(days=30)).isoformat()

        response = self.table.scan(
            FilterExpression=Attr("reported_at").gte(cutoff),
            Limit=100,
        )
        items = response.get("Items", [])

        # This is a placeholder - real similarity uses AI provider
        return [Incident.from_dynamodb_item(item) for item in items]


class DynamoDBStatusHistoryRepository(StatusHistoryRepository):
    """DynamoDB implementation of status history repository."""

    def __init__(self):
        settings = get_settings()
        self.table_name = settings.history_table
        self.region = settings.aws_region
        self.endpoint = settings.dynamodb_endpoint

        config = Config(
            region_name=self.region,
            retries={"max_attempts": 3, "mode": "adaptive"},
        )

        if self.endpoint:
            self.resource = boto3.resource(
                "dynamodb",
                endpoint_url=self.endpoint,
                config=config,
            )
        else:
            self.resource = boto3.resource("dynamodb", config=config)

        self.table = self.resource.Table(self.table_name)

    async def create(self, history: StatusHistory) -> StatusHistory:
        """Create a new status history record."""
        item = history.to_dynamodb_item()
        self.table.put_item(Item=item)
        return history

    async def get_by_incident_id(self, incident_id: UUID) -> List[StatusHistory]:
        """Get all status history for an incident."""
        response = self.table.query(
            KeyConditionExpression=Key("PK").eq(f"INCIDENT#{incident_id}"),
            ScanIndexForward=True,  # Ascending by SK (timestamp)
        )
        items = response.get("Items", [])
        return [StatusHistory.from_dynamodb_item(item) for item in items]