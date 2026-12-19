# Frostline Backend

Python FastAPI backend for the Frostline Campus Winter Incident Coordinator.

## Quick Start

### Prerequisites

- Python 3.11+
- uv (recommended) or pip

### Installation

```bash
cd backend

# Using uv (recommended)
uv pip install -e ".[dev]"

# Or using pip
pip install -e ".[dev]"
```

### Configuration

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

### Running the Server

```bash
# Development server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or using the built-in runner
python -m app.main
```

The API will be available at:
- API: http://localhost:8000/api/v1
- Health: http://localhost:8000/api/v1/health
- Docs: http://localhost:8000/docs (Swagger UI)
- ReDoc: http://localhost:8000/redoc

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api.py -v
```

## Architecture

### Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration management
│   ├── api/                 # API layer
│   │   ├── routes.py        # API endpoints
│   │   └── schemas.py       # Request/response models
│   ├── models/              # Data models
│   │   ├── incident.py      # Incident entity
│   │   ├── status.py        # Status transitions & history
│   │   ├── priority.py      # Priority engine
│   │   └── ai_extraction.py # AI extraction models
│   ├── providers/           # AI providers
│   │   ├── base.py          # Abstract provider interface
│   │   ├── local_mock.py    # Local mock provider (dev)
│   │   └── bedrock.py       # AWS Bedrock provider (prod)
│   ├── persistence/         # Data persistence
│   │   ├── base.py          # Repository interfaces
│   │   ├── sqlite.py        # SQLite implementation (local)
│   │   └── dynamodb.py      # DynamoDB implementation (prod)
│   └── services/            # Business logic
│       ├── incident_service.py
│       ├── duplicate_service.py
│       └── priority_service.py
├── tests/                   # Test suite
├── requirements.txt         # Dependencies
├── pyproject.toml          # Project config
└── pytest.ini             # Pytest config
```

### Key Features

1. **Incident Management**: Submit, list, retrieve, and update incidents
2. **AI Extraction**: Structured data extraction from raw text
3. **Duplicate Detection**: Similarity-based duplicate detection
4. **Priority Engine**: Deterministic, explainable priority scoring
5. **Status Transitions**: Validated status lifecycle management
6. **Pluggable Persistence**: SQLite (local) / DynamoDB (production)
7. **Pluggable AI Providers**: Local mock (dev) / Bedrock (production)

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/health | Health check |
| POST | /api/v1/incidents | Submit new incident |
| GET | /api/v1/incidents | List incidents (with filters) |
| GET | /api/v1/incidents/{id} | Get incident by ID |
| PATCH | /api/v1/incidents/{id} | Admin update incident |
| POST | /api/v1/incidents/{id}/transition | Transition status |
| GET | /api/v1/incidents/{id}/history | Get status history |

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| ENVIRONMENT | local | `local` or `production` |
| AI_PROVIDER | local-mock | `local-mock` or `bedrock` |
| DUPLICATE_THRESHOLD | 0.85 | Similarity threshold |
| AWS_REGION | us-east-1 | AWS region |
| DYNAMODB_ENDPOINT | (none) | Local DynamoDB endpoint |
| INCIDENTS_TABLE | frostline-incidents | DynamoDB table name |
| HISTORY_TABLE | frostline-status-history | DynamoDB table name |
| API_HOST | 0.0.0.0 | Server host |
| API_PORT | 8000 | Server port |
| CORS_ORIGINS | http://localhost:5173 | Allowed CORS origins |

### Local Development with LocalStack

```bash
# Start LocalStack
docker run -d -p 4566:4566 localstack/localstack

# Set endpoint
export DYNAMODB_ENDPOINT=http://localhost:4566
```

## Deployment

### AWS SAM

```bash
cd infra
sam build
sam deploy --guided
```

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Priority Engine

The priority engine calculates a score (0-100) based on:

| Factor | Weight | Description |
|--------|--------|-------------|
| Category Urgency | 30% | ICE/SNOW=100, HEATING=90, POWER=85, ACCESSIBILITY=80, OTHER=50 |
| Affected Population | 20% | campus-wide=100, building=70, area=40, individual=10 |
| Time Sensitivity | 25% | <1h=100, <6h=80, <24h=50, >24h=20 |
| Report Credibility | 15% | multiple=100, with contact=70, anonymous=40 |
| AI Confidence | 10% | 0-100 mapping |

Priority Bands:
- CRITICAL: ≥80
- HIGH: 60-79
- MEDIUM: 40-59
- LOW: <40

## Status Transitions

```
SUBMITTED → UNDER_REVIEW, REJECTED
UNDER_REVIEW → IN_PROGRESS, REJECTED, SUBMITTED
IN_PROGRESS → RESOLVED, UNDER_REVIEW
RESOLVED → CLOSED, IN_PROGRESS
CLOSED → (terminal)
REJECTED → SUBMITTED
```

## License

MIT