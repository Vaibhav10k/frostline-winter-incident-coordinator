// Real backend client. Active when VITE_API_BASE_URL is set. The only file that calls fetch.
import { ApiError, type FrostlineService, type ListIncidentsFilters, type CreateIncidentPayload, type UpdateIncidentPayload, type CreatedIncident, type Incident, type IncidentListItem, type DashboardSummary, type HistoryEntry, type DuplicateMatch, type UpdatedIncident, type ListResponse } from "./types";

const BASE_URL = String(import.meta.env["VITE_API_BASE_URL"] ?? "").replace(/\/$/, "");
const BASE_PATH = "/api/v1";

const FALLBACK_MESSAGES: Record<number, string> = {
  400: "Some of the information sent was not valid.",
  401: "You need to sign in to do this.",
  403: "You do not have permission to do this.",
  404: "This incident could not be found.",
  409: "This change is not allowed for the incident's current status.",
  500: "The Frostline server ran into a problem. Please try again.",
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${BASE_PATH}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", Accept: "application/json" },
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Could not reach the Frostline server.");
  }
  if (!response.ok) {
    let code = "UNKNOWN_ERROR";
    let message = FALLBACK_MESSAGES[response.status] ?? `Request failed (${response.status}).`;
    let details: Record<string, unknown> = {};
    try {
      const body = (await response.json()) as {
        error?: { code?: string; message?: string; details?: Record<string, unknown> };
      };
      code = body.error?.code ?? code;
      message = body.error?.message ?? message;
      details = body.error?.details ?? details;
    } catch {
      // Body was not JSON: keep the fallback message.
    }
    throw new ApiError(response.status, code, message, details);
  }
  return (await response.json()) as T;
}

function toQuery(filters: ListIncidentsFilters = {}): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  const query = params.toString();
  return query ? `?${query}` : "";
}

const id = (incidentId: string) => encodeURIComponent(incidentId);

export const httpService: FrostlineService = {
  createIncident: (payload: CreateIncidentPayload) =>
    request<{ data: CreatedIncident }>("/incidents", { method: "POST", body: JSON.stringify(payload) }),
  listIncidents: (filters?: ListIncidentsFilters) =>
    request<ListResponse>(`/incidents${toQuery(filters)}`),
  getIncident: (incidentId: string) =>
    request<{ data: Incident }>(`/incidents/${id(incidentId)}`),
  updateIncident: (incidentId: string, payload: UpdateIncidentPayload) =>
    request<{ data: UpdatedIncident }>(`/incidents/${id(incidentId)}`, { method: "PATCH", body: JSON.stringify(payload) }),
  getIncidentHistory: (incidentId: string) =>
    request<{ history: HistoryEntry[]; total: number }>(`/incidents/${id(incidentId)}/history`),
  getIncidentDuplicates: (incidentId: string) =>
    request<{ data: { incident_id: string; matches: DuplicateMatch[] } }>(`/incidents/${id(incidentId)}/duplicates`),
  getDashboardSummary: () =>
    request<{ data: DashboardSummary }>("/dashboard/summary"),
};
