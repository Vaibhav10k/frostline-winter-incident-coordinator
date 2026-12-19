# Frostline Frontend

React + Vite + TanStack Router SPA for the Frostline Campus Winter Incident Coordinator.

## Quick Start

```bash
# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Edit .env.local with your backend URL (default: http://localhost:8000)

# Start development server
npm run dev
```

The app will be available at `http://localhost:5173`.

## Backend Contract

This frontend is designed to work with the Frostline backend API. The backend is the source of truth.

Key endpoints:
- `GET /api/v1/health`
- `POST /api/v1/incidents` - Create incident (expects `raw_text`, not structured location)
- `GET /api/v1/incidents` - List with offset/limit pagination
- `GET /api/v1/incidents/{id}` - Get incident by ID
- `PATCH /api/v1/incidents/{id}` - Update incident (uses `assignee` field)
- `POST /api/v1/incidents/{id}/transition` - Status transition
- `GET /api/v1/incidents/{id}/history` - Status history
- `GET /api/v1/incidents/{id}/duplicates` - Duplicate detection
- `GET /api/v1/dashboard/summary` - Dashboard summary

## Canonical Enums

The frontend uses the same canonical enum values as the backend:
- **Categories**: `ICE`, `SNOW`, `HEATING`, `POWER`, `ACCESSIBILITY`, `OTHER`
- **Statuses**: `SUBMITTED`, `UNDER_REVIEW`, `ASSIGNED`, `IN_PROGRESS`, `RESOLVED`, `CLOSED`, `REJECTED`
- **Priorities**: `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`

## Mock Mode

When `VITE_API_BASE_URL` is not set, the app runs in mock mode with an in-memory backend. This is useful for development without a running backend.

To enable mock mode:
```bash
# Remove or comment out VITE_API_BASE_URL in .env.local
# VITE_API_BASE_URL=
npm run dev
```

## Available Scripts

```bash
npm run dev       # Start development server
npm run build     # Production build
npm run preview   # Preview production build
npm run typecheck # TypeScript type checking
npm run lint      # Run oxlint
```

## Tech Stack

- React 19 + TypeScript
- Vite 8
- TanStack Router (file-based routing)
- TanStack React Query (server state)
- Tailwind CSS v4
- Radix UI primitives
- Lucide React icons
- Sonner (toasts)
- React Hook Form + Zod (forms)

## Project Structure

```
src/
├── components/
│   ├── frostline/     # Domain-specific components
│   └── ui/            # Reusable UI primitives
├── config/            # Static configuration (administrators, buildings)
├── hooks/             # Custom React hooks
├── lib/               # Utilities, labels, validation
├── routes/            # TanStack Router file-based routes
│   ├── _admin/        # Admin routes (dashboard, incidents, etc.)
│   └── index.tsx      # Public report form
├── services/          # API layer
│   ├── httpService.ts # Real backend client
│   ├── mock/          # Mock service for development
│   ├── queries.ts     # React Query hooks
│   └── types.ts       # Shared types matching backend contract
├── main.tsx           # Entry point
├── router.tsx         # Router configuration
├── routeTree.gen.ts   # Auto-generated route tree
└── styles.css         # Global styles + Tailwind
```

## Integration Notes

1. **Incident Creation**: Backend expects `raw_text` (string), not structured description + location. The report form combines building/room into the raw text.
2. **Location**: Backend stores location as a plain string, not `{building, room}` object.
3. **Assignment Field**: Backend uses `assignee` in PATCH requests, not `assigned_to`.
4. **Pagination**: Backend uses `limit`/`offset`, not cursor-based pagination.
5. **History**: Available via separate `/history` endpoint, not embedded in incident detail.
6. **Status Transitions**: Backend validates transitions via `/transition` endpoint. Frontend also uses `/incidents/{id}` PATCH for status changes.

## Running with Backend

```bash
# Terminal 1: Start backend (from backend directory)
cd ../backend
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend
npm run dev
```

Then open `http://localhost:5173`.