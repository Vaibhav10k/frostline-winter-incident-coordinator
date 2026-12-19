# Frostline Implementation Specification

## Overview

Frostline is an AI-powered Campus Winter Incident Coordinator that transforms scattered winter complaints into structured incidents for review, prioritization, assignment, and tracking.

## Core Components

### 1. Data Models

#### Incident
- `id`: UUID (primary key)
- `title`: String (max 200 chars)
- `description`: String (max 5000 chars)
- `location`: String (max 500 chars)
- `reported_at`: ISO 8601 datetime
- `status`: Enum (SUBMITTED, UNDER_REVIEW, IN_PROGRESS, RESOLVED, CLOSED, REJECTED)
- `priority`: Enum (LOW, MEDIUM, HIGH, CRITICAL)
- `priority_score`: Float (0-100, computed)
- `reporter_name`: String (optional, max 100 chars)
- `reporter_contact`: String (optional, max 200 chars)
- `category`: Enum (ICE, SNOW, HEATING, POWER, ACCESSIBILITY, OTHER)
- `ai_extracted`: Boolean (whether AI extraction was used)
- `ai_confidence`: Float (0-1, confidence in AI extraction)
- `duplicate_of`: UUID (optional, references another incident)
- `created_at`: ISO 8601 datetime
- `updated_at`: ISO 8601 datetime

#### StatusHistory
- `id`: UUID
- `incident_id`: UUID (foreign key)
- `from_status`: Enum
- `to_status`: Enum
- `changed_by`: String (user/admin identifier)
- `reason`: String (optional)
- `changed_at`: ISO 8601 datetime

#### AIStructuredData (from AI extraction)
- `title`: String
- `description`: String
- `location`: String
- `category`: Enum
- `urgency_indicators`: List of Strings
- `affected_population`: String (optional)
- `suggested_priority`: Enum

### 2. AI Provider Adapter

**Interface: `AIProvider`**
- `extract_structured_data(raw_text: str) -> AIStructuredData`
- `calculate_similarity(text1: str, text2: str) -> float` (0-1)
- `provider_name: str` (e.g., "local-mock", "bedrock")

**Providers:**
- `LocalMockProvider` - Deterministic mock for local development (clearly labeled)
- `BedrockProvider` - AWS Bedrock integration (for production)

### 3. Duplicate Detection

- Uses AI provider's `calculate_similarity` on incident title + description
- Threshold: 0.85 (configurable)
- When duplicate detected:
  - New incident marked with `duplicate_of` pointing to existing
  - Status set to `SUBMITTED` (requires admin review)
  - Admin sees both incidents in review queue

### 4. Priority Engine

Deterministic, explainable scoring (0-100):

| Factor | Weight | Calculation |
|--------|--------|-------------|
| Category urgency | 30% | ICE/SNOW=100, HEATING=90, POWER=85, ACCESSIBILITY=80, OTHER=50 |
| Affected population | 20% | "campus-wide"=100, "building"=70, "area"=40, "individual"=10 |
| Time sensitivity | 25% | Hours since report: <1h=100, <6h=80, <24h=50, >24h=20 |
| Report credibility | 15% | Multiple reports=100, single with contact=70, anonymous=40 |
| AI confidence | 10% | Direct mapping 0-100 |

**Priority Bands:**
- CRITICAL: ≥80
- HIGH: 60-79
- MEDIUM: 40-59
- LOW: <40

### 5. Status Transitions

Valid transitions:
```
SUBMITTED → UNDER_REVIEW, REJECTED
UNDER_REVIEW → IN_PROGRESS, REJECTED, SUBMITTED
IN_PROGRESS → RESOLVED, UNDER_REVIEW
RESOLVED → CLOSED, IN_PROGRESS
CLOSED → (terminal)
REJECTED → SUBMITTED (reopen)
```

All transitions recorded in `StatusHistory`.

### 6. Persistence

**Local Development:** SQLite with DynamoDB-compatible schema (single-table design)
**Production:** DynamoDB

**Table: `frostline-incidents`**
- PK: `INCIDENT#<id>`
- SK: `META`
- GSI1PK: `STATUS#<status>` / GSI1SK: `reported_at`
- GSI2PK: `CATEGORY#<category>` / GSI2SK: `priority_score`

**Table: `frostline-status-history`**
- PK: `INCIDENT#<incident_id>`
- SK: `HISTORY#<timestamp>#<id>`

### 7. API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /incidents | Submit new incident |
| GET | /incidents | List incidents (with filters) |
| GET | /incidents/{id} | Get incident by ID |
| PATCH | /incidents/{id} | Admin update (status, priority, assignment) |
| GET | /incidents/{id}/history | Get status history |
| POST | /incidents/{id}/transition | Transition status (admin) |
| GET | /health | Health check |

### 8. Configuration

Environment variables:
- `ENVIRONMENT`: "local" | "production"
- `AI_PROVIDER`: "local-mock" | "bedrock"
- `DUPLICATE_THRESHOLD`: float (default 0.85)
- `DYNAMODB_ENDPOINT`: local endpoint URL (optional)
- `AWS_REGION`: AWS region
- `INCIDENTS_TABLE`: DynamoDB table name
- `HISTORY_TABLE`: DynamoDB table name

## File Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration management
│   ├── models/
│   │   ├── __init__.py
│   │   ├── incident.py         # Incident data model
│   │   ├── status.py           # Status enums and history
│   │   ├── priority.py         # Priority engine
│   │   └── ai_extraction.py    # AI structured data
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py             # AIProvider interface
│   │   ├── local_mock.py       # Local mock provider
│   │   └── bedrock.py          # Bedrock provider (stub)
│   ├── persistence/
│   │   ├── __init__.py
│   │   ├── base.py             # Repository interface
│   │   ├── dynamodb.py         # DynamoDB implementation
│   │   └── sqlite.py           # SQLite implementation (local)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── incident_service.py # Incident business logic
│   │   ├── duplicate_service.py # Duplicate detection
│   │   └── priority_service.py # Priority calculation
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py           # API routes
│   │   └── schemas.py          # Pydantic request/response models
│   └── utils/
│       ├── __init__.py
│       └── datetime.py         # DateTime utilities
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Pytest fixtures
│   ├── test_models.py
│   ├── test_priority_engine.py
│   ├── test_duplicate_detection.py
│   ├── test_incident_service.py
│   ├── test_api.py
│   └── test_providers.py
├── requirements.txt
├── pyproject.toml
└── pytest.ini
```

## Dependencies

- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `pydantic` - Data validation
- `pydantic-settings` - Configuration
- `boto3` - AWS SDK
- `pytest` - Testing
- `pytest-asyncio` - Async testing
- `httpx` - Test client
- `python-dotenv` - Environment loading
- `ulid-py` - ULID generation (ordered IDs)