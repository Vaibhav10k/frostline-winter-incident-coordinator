// Frostline API contract - mirrors backend exactly. Do not rename fields.
// Source: backend/app/api/routes.py, backend/app/api/schemas.py, backend/app/models/incident.py

export const CATEGORIES = [
  "ICE",
  "SNOW",
  "HEATING",
  "POWER",
  "ACCESSIBILITY",
  "OTHER",
] as const;
export type Category = (typeof CATEGORIES)[number];

export const STATUSES = [
  "SUBMITTED",
  "UNDER_REVIEW",
  "ASSIGNED",
  "IN_PROGRESS",
  "RESOLVED",
  "CLOSED",
  "REJECTED",
] as const;
export type Status = (typeof STATUSES)[number];

export const PRIORITY_LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"] as const;
export type PriorityLevel = (typeof PRIORITY_LEVELS)[number];

export const SEVERITIES = ["LOW", "MEDIUM", "HIGH", "CRITICAL"] as const;
export type Severity = (typeof SEVERITIES)[number];

/** Location is a simple string in the backend */
export type Location = string;

/** Row returned by GET /incidents */
export interface IncidentListItem {
  id: string;
  title: string;
  description: string;
  location: Location;
  reported_at: string;
  status: Status;
  priority: PriorityLevel;
  priority_score: number;
  reporter_name: string | null;
  reporter_contact: string | null;
  category: Category;
  ai_extracted: boolean;
  ai_confidence: number;
  duplicate_of: string | null;
  created_at: string;
  updated_at: string;
  assigned_to: string | null;
}

/** History entry from GET /incidents/{id}/history */
export interface HistoryEntry {
  id: string;
  incident_id: string;
  from_status: Status | null;
  to_status: Status;
  changed_by: string;
  note: string | null;
  changed_at: string;
}

/** Canonical incident object, as returned by GET /incidents/{id} */
export interface Incident extends IncidentListItem {
  priority_reasons: string[];
  resolved_at: string | null;
  resolution_note: string | null;
  assigned_to: string | null;
  history: HistoryEntry[];
  possible_duplicates: DuplicateMatch[];
  ai_provider: string | null;
}

/** Duplicate match from GET /incidents/{id}/duplicates */
export interface DuplicateMatch {
  incident_id: string;
  title: string;
  similarity_score: number;
  reason: string;
  status: Status;
}

/** Response data of POST /incidents */
export interface CreatedIncident extends IncidentListItem {
  priority_reasons: string[];
  possible_duplicates: DuplicateMatch[];
  updated_at: string;
}

export interface CreateIncidentPayload {
  raw_text: string;
  reporter_name?: string | null;
  reporter_contact?: string | null;
  use_ai_extraction?: boolean;
}

export interface ListIncidentsFilters {
  status?: string | undefined;
  category?: Category | undefined;
  priority?: PriorityLevel | undefined;
  from_date?: string | undefined;
  to_date?: string | undefined;
  limit?: number | undefined;
  offset?: number | undefined;
  sort_by?: string | undefined;
  sort_order?: "asc" | "desc" | undefined;
}

export interface UpdateIncidentPayload {
  title?: string;
  description?: string;
  location?: string;
  status?: Status;
  priority?: PriorityLevel;
  category?: Category;
  assignee?: string | null;
  admin_notes?: string;
  priority_override?: { level: PriorityLevel; reason: string };
  resolution_note?: string;
}

export type UpdatedIncident = Pick<Incident, "id"> & Partial<Incident>;

export interface DashboardRecentIncident {
  incident_id: string;
  title: string;
  category: Category;
  priority_level: PriorityLevel;
  status: Status;
  created_at: string;
}

export interface DashboardSummary {
  total_incidents: number;
  open_incidents: number;
  in_progress_incidents: number;
  resolved_incidents: number;
  by_priority: Record<PriorityLevel, number>;
  by_category: Record<Category, number>;
  recent_incidents: DashboardRecentIncident[];
}

export interface Envelope<T> {
  data: T;
}

export interface ListResponse {
  incidents: IncidentListItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface FrostlineService {
  /** POST /api/v1/incidents */
  createIncident(payload: CreateIncidentPayload): Promise<Envelope<CreatedIncident>>;
  /** GET /api/v1/incidents */
  listIncidents(filters?: ListIncidentsFilters): Promise<ListResponse>;
  /** GET /api/v1/incidents/{id} */
  getIncident(incidentId: string): Promise<Envelope<Incident>>;
  /** PATCH /api/v1/incidents/{id} */
  updateIncident(
    incidentId: string,
    payload: UpdateIncidentPayload,
  ): Promise<Envelope<UpdatedIncident>>;
  /** GET /api/v1/incidents/{id}/history */
  getIncidentHistory(
    incidentId: string,
  ): Promise<{ history: HistoryEntry[]; total: number }>;
  /** GET /api/v1/incidents/{id}/duplicates */
  getIncidentDuplicates(
    incidentId: string,
  ): Promise<Envelope<{ incident_id: string; matches: DuplicateMatch[] }>>;
  /** GET /api/v1/dashboard/summary */
  getDashboardSummary(): Promise<Envelope<DashboardSummary>>;
}

/** Standard error: { "error": { "code", "message", "details" } } plus the HTTP status. */
export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;
  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}
