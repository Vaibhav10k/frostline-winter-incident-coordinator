# Frostline API Contract

## Base URL
- Local: `http://localhost:8000`
- Production: `https://<api-id>.execute-api.<region>.amazonaws.com/prod`

## Authentication
Currently none (admin endpoints protected by infrastructure-level auth in production).

## Content Type
`application/json`

## Error Response Format
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description",
    "details": {}
  }
}
```

## Common Error Codes
- `VALIDATION_ERROR` - Request validation failed (400)
- `NOT_FOUND` - Resource not found (404)
- `CONFLICT` - Duplicate or state conflict (409)
- `INTERNAL_ERROR` - Server error (500)
- `INVALID_TRANSITION` - Invalid status transition (400)

---

## Endpoints

### 1. Health Check
**GET** `/health`

**Response 200:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "local",
  "ai_provider": "local-mock"
}
```

---

### 2. Submit Incident
**POST** `/incidents`

**Request Body:**
```json
{
  "raw_text": "string (required, max 10000 chars)",
  "reporter_name": "string (optional, max 100 chars)",
  "reporter_contact": "string (optional, max 200 chars)",
  "use_ai_extraction": "boolean (optional, default true)"
}
```

**Response 201:**
```json
{
  "id": "uuid",
  "title": "string",
  "description": "string",
  "location": "string",
  "reported_at": "ISO 8601 datetime",
  "status": "SUBMITTED",
  "priority": "MEDIUM",
  "priority_score": 45.5,
  "reporter_name": "string|null",
  "reporter_contact": "string|null",
  "category": "ICE",
  "ai_extracted": true,
  "ai_confidence": 0.92,
  "ai_provider": "local-mock",
  "assigned_to": null,
  "duplicate_of": "uuid|null",
  "created_at": "ISO 8601 datetime",
  "updated_at": "ISO 8601 datetime"
}
```

**Response 400:** Validation error
**Response 409:** Duplicate detected (incident created with `duplicate_of` set)

---

### 3. List Incidents
**GET** `/incidents`

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `status` | string | Filter by status (comma-separated for multiple) |
| `category` | string | Filter by category |
| `priority` | string | Filter by priority |
| `from_date` | ISO 8601 | Filter reported_at >= |
| `to_date` | ISO 8601 | Filter reported_at <= |
| `limit` | integer | Max results (default 50, max 200) |
| `offset` | integer | Pagination offset (default 0) |
| `sort_by` | string | Sort field: `reported_at`, `priority_score`, `updated_at` |
| `sort_order` | string | `asc` or `desc` (default `desc`) |

**Response 200:**
```json
{
  "incidents": [
    {
      "id": "uuid",
      "title": "string",
      "description": "string",
      "location": "string",
      "reported_at": "ISO 8601 datetime",
      "status": "SUBMITTED",
      "priority": "MEDIUM",
      "priority_score": 45.5,
      "reporter_name": "string|null",
      "reporter_contact": "string|null",
      "category": "ICE",
      "ai_extracted": true,
      "ai_confidence": 0.92,
      "ai_provider": "local-mock",
      "assigned_to": null,
      "duplicate_of": "uuid|null",
      "created_at": "ISO 8601 datetime",
      "updated_at": "ISO 8601 datetime"
    }
  ],
  "total": 100,
  "limit": 50,
  "offset": 0
}
```

---

### 4. Get Incident by ID
**GET** `/incidents/{id}`

**Response 200:** Incident object (same as list item)

**Response 404:** Not found

---

### 5. Admin Update Incident
**PATCH** `/incidents/{id}`

**Request Body:** (all fields optional)
```json
{
  "title": "string (max 200)",
  "description": "string (max 5000)",
  "location": "string (max 500)",
  "status": "enum (SUBMITTED|UNDER_REVIEW|IN_PROGRESS|RESOLVED|CLOSED|REJECTED)",
  "priority": "enum (LOW|MEDIUM|HIGH|CRITICAL)",
  "category": "enum (ICE|SNOW|HEATING|POWER|ACCESSIBILITY|OTHER)",
  "assignee": "string (max 100)",
  "admin_notes": "string (max 2000)"
}
```

**Response 200:** Updated incident object

**Response 400:** Validation error or invalid transition
**Response 404:** Not found
**Response 409:** Conflict (e.g., duplicate_of target doesn't exist)

---

### 6. Get Incident Status History
**GET** `/incidents/{id}/history`

**Response 200:**
```json
{
  "history": [
    {
      "id": "uuid",
      "incident_id": "uuid",
      "from_status": "SUBMITTED|null",
      "to_status": "UNDER_REVIEW",
      "changed_by": "admin@campus.edu",
      "reason": "string|null",
      "changed_at": "ISO 8601 datetime"
    }
  ],
  "total": 5
}
```

**Response 404:** Incident not found

---

### 7. Transition Incident Status (Admin)
**POST** `/incidents/{id}/transition`

**Request Body:**
```json
{
  "to_status": "enum (required)",
  "reason": "string (optional, max 1000)",
  "changed_by": "string (required, max 100)"
}
```

**Valid Transitions:**
- SUBMITTED → UNDER_REVIEW, REJECTED
- UNDER_REVIEW → IN_PROGRESS, REJECTED, SUBMITTED
- IN_PROGRESS → RESOLVED, UNDER_REVIEW
- RESOLVED → CLOSED, IN_PROGRESS
- REJECTED → SUBMITTED

**Response 200:** Updated incident object with new status

**Response 400:** Invalid transition or validation error
**Response 404:** Not found

---

## Data Types

### IncidentStatus Enum
- `SUBMITTED` - Initial state after submission
- `UNDER_REVIEW` - Admin reviewing
- `IN_PROGRESS` - Being worked on
- `RESOLVED` - Issue fixed, awaiting closure
- `CLOSED` - Final state
- `REJECTED` - Not a valid incident

### IncidentPriority Enum
- `LOW` - Minor issue
- `MEDIUM` - Standard priority
- `HIGH` - Urgent
- `CRITICAL` - Immediate attention required

### IncidentCategory Enum
- `ICE` - Ice-related hazard
- `SNOW` - Snow accumulation/removal
- `HEATING` - Heating system failure
- `POWER` - Power outage
- `ACCESSIBILITY` - Accessibility barrier
- `OTHER` - Other winter-related issue

---

## Rate Limits (Production)
- 100 requests/minute per IP for submission
- 500 requests/minute per IP for reads
- Admin endpoints: infrastructure-level limits

---

## Webhooks (Future)
Not implemented in MVP.