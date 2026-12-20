// MOCK ONLY. In-memory stand-in for the Frostline backend, answering with the same response
// shapes as /api/v1. Used while VITE_API_BASE_URL is not set; data resets on page reload.
import {
  ApiError,
  CATEGORIES,
  PRIORITY_LEVELS,
  type DuplicateMatch,
  type FrostlineService,
  type Incident,
  type IncidentListItem,
  type HistoryEntry,
  type DashboardSummary,
  type CreateIncidentPayload,
  type UpdateIncidentPayload,
  type CreatedIncident,
  type ListResponse,
  type Status,
  type Category,
  type PriorityLevel,
} from "../types";
import { mockExtract } from "./classifier";
import { MOCK_ADMIN_ID, buildSeedIncidents, mockIncidentId } from "./mockData";

const LATENCY_MS = import.meta.env.MODE === "test" ? 0 : 450;
const LEVEL_SCORE = { CRITICAL: 90, HIGH: 70, MEDIUM: 45, LOW: 15 } as const;

let store: Incident[] | null = null;

function incidents(): Incident[] {
  store ??= buildSeedIncidents(Date.now());
  return store;
}

/** Test helper: start again from the seed data. */
export function resetMockStore(): void {
  store = null;
}

function respond<T>(value: T): Promise<T> {
  const copy = structuredClone(value);
  return new Promise((resolve) => setTimeout(() => resolve(copy), LATENCY_MS));
}

function fail(status: number, code: string, message: string): Promise<never> {
  return new Promise((_, reject) =>
    setTimeout(() => reject(new ApiError(status, code, message)), LATENCY_MS),
  );
}

function toListItem(i: Incident): IncidentListItem {
  return {
    id: i.id,
    title: i.title,
    description: i.description,
    location: i.location,
    reported_at: i.reported_at,
    status: i.status,
    priority: i.priority,
    priority_score: i.priority_score,
    reporter_name: i.reporter_name,
    reporter_contact: i.reporter_contact,
    category: i.category,
    ai_extracted: i.ai_extracted,
    ai_confidence: i.ai_confidence,
    duplicate_of: i.duplicate_of,
    created_at: i.created_at,
    updated_at: i.updated_at,
    assigned_to: i.assigned_to,
  };
}

function words(text: string): Set<string> {
  return new Set(text.toLowerCase().match(/[a-z]{4,}/g) ?? []);
}

function findDuplicates(incident: Incident): DuplicateMatch[] {
  const own = words(incident.description);
  return incidents()
    .filter(
      (other) =>
        other.id !== incident.id &&
        other.category === incident.category &&
        other.location === incident.location,
    )
    .map((other) => {
      const theirs = words(other.description);
      const shared = [...own].filter((w) => theirs.has(w)).length;
      const overlap = shared / Math.max(1, Math.min(own.size, theirs.size));
      return {
        incident_id: other.id,
        title: other.title,
        similarity_score: Number(Math.min(0.97, 0.6 + overlap * 0.5).toFixed(2)),
        reason:
          overlap > 0.3
            ? "Similar category, location and description"
            : "Same category and building",
        status: other.status,
      };
    })
    .sort((a, b) => b.similarity_score - a.similarity_score);
}

export const mockService: FrostlineService = {
  createIncident(payload: CreateIncidentPayload) {
    const rawText = payload.raw_text?.trim() ?? "";
    if (!rawText) {
      return fail(400, "VALIDATION_ERROR", "Incident description is required.");
    }

    const now = new Date().toISOString();
    const all = incidents();
    const extracted = mockExtract(rawText, "", null);
    const incident: Incident = {
      id: mockIncidentId(all.length + 1),
      title: extracted.title,
      description: rawText,
      location: "Location not specified",
      reported_at: now,
      status: "SUBMITTED",
      priority: extracted.priority,
      priority_score: extracted.priority_score,
      priority_reasons: extracted.priority_reasons,
      reporter_name: payload.reporter_name ?? null,
      reporter_contact: payload.reporter_contact ?? null,
      category: extracted.category,
      ai_extracted: true,
      ai_confidence: extracted.ai_extraction.confidence,
      ai_provider: extracted.ai_extraction.provider,
      duplicate_of: null,
      created_at: now,
      updated_at: now,
      resolved_at: null,
      resolution_note: null,
      assigned_to: null,
      history: [
        { id: mockIncidentId(0), incident_id: "", from_status: null, to_status: "SUBMITTED", changed_by: "system", note: "Report received and analysed.", changed_at: now },
      ],
      possible_duplicates: [],
    };
    all.push(incident);
    return respond({
      data: {
        ...toListItem(incident),
        priority_reasons: incident.priority_reasons,
        possible_duplicates: findDuplicates(incident),
        updated_at: now,
      },
    });
  },

  listIncidents(filters: any = {}) {
    const q = filters.q?.trim().toLowerCase();
    const building = filters.building?.trim().toLowerCase();
    const matches = incidents()
      .filter((i) => !filters.status || i.status === filters.status)
      .filter((i) => !filters.priority || i.priority === filters.priority)
      .filter((i) => !filters.category || i.category === filters.category)
      .filter((i) => !building || i.location.toLowerCase().includes(building))
      .filter(
        (i) =>
          !q ||
          [i.id, i.title, i.description, i.location].some(
            (field) => field.toLowerCase().includes(q),
          ),
      )
      .sort((a, b) => b.reported_at.localeCompare(a.reported_at));

    const limit = filters.limit ?? 20;
    const offset = Number(filters.offset ?? 0) || 0;
    const page = matches.slice(offset, offset + limit);
    return respond({
      incidents: page.map(toListItem),
      total: matches.length,
      limit,
      offset,
    });
  },

  getIncident(incidentId: string) {
    const incident = incidents().find((i) => i.id === incidentId);
    if (!incident) return fail(404, "NOT_FOUND", "Incident not found.");
    return respond({ data: incident });
  },

  updateIncident(incidentId: string, payload: UpdateIncidentPayload) {
    const incident = incidents().find((i) => i.id === incidentId);
    if (!incident) return fail(404, "NOT_FOUND", "Incident not found.");

    const nextStatus = payload.status ?? incident.status;
    const nextAssignee =
      payload.assignee !== undefined ? payload.assignee : incident.assigned_to;
    const nextNote = (payload.resolution_note ?? incident.resolution_note ?? "").trim();

    if ((nextStatus === "ASSIGNED" || nextStatus === "IN_PROGRESS") && !nextAssignee) {
      return fail(
        409,
        "INVALID_STATE_TRANSITION",
        "Assign an administrator before moving this incident forward.",
      );
    }
    if (nextStatus === "RESOLVED" && !nextNote) {
      return fail(400, "VALIDATION_ERROR", "A resolution note is required to resolve an incident.");
    }
    if (payload.priority_override && !payload.priority_override.reason.trim()) {
      return fail(400, "VALIDATION_ERROR", "A reason is required to override the priority.");
    }

    const now = new Date().toISOString();
    const notes: string[] = [];
    if (nextAssignee !== incident.assigned_to) {
      notes.push(nextAssignee ? `Assigned to ${nextAssignee}.` : "Assignment removed.");
    }
    if (payload.priority_override) {
      const { level, reason } = payload.priority_override;
      incident.priority = level;
      incident.priority_score = LEVEL_SCORE[level];
      incident.priority_reasons = [`Administrator override: ${reason.trim()}`];
      notes.push(`Priority set to ${level}: ${reason.trim()}`);
    }
    if (nextStatus === "RESOLVED" && incident.status !== "RESOLVED") notes.push(nextNote);

    if (nextStatus !== incident.status || notes.length > 0) {
      incident.history.push({
        id: mockIncidentId(incident.history.length),
        incident_id: incidentId,
        from_status: incident.status,
        to_status: nextStatus,
        changed_by: MOCK_ADMIN_ID,
        note: notes.join(" ") || null,
        changed_at: now,
      });
    }
    incident.resolved_at =
      nextStatus === "RESOLVED" ? (incident.resolved_at ?? now) : null;
    incident.status = nextStatus;
    incident.assigned_to = nextAssignee;
    incident.resolution_note = nextNote || null;
    incident.updated_at = now;
    return respond({ data: incident });
  },

  getIncidentHistory(incidentId: string) {
    const incident = incidents().find((i) => i.id === incidentId);
    if (!incident) return fail(404, "NOT_FOUND", "Incident not found.");
    const history = incident.history.map((h, idx) => ({
      id: h.id ?? mockIncidentId(idx),
      incident_id: incidentId,
      from_status: h.from_status,
      to_status: h.to_status,
      changed_by: h.changed_by,
      note: h.note,
      changed_at: h.changed_at,
    }));
    return respond({ history, total: history.length });
  },

  getIncidentDuplicates(incidentId: string) {
    const incident = incidents().find((i) => i.id === incidentId);
    if (!incident) return fail(404, "NOT_FOUND", "Incident not found.");
    return respond({ data: { incident_id: incidentId, matches: findDuplicates(incident) } });
  },

  getDashboardSummary() {
    const all = incidents();
    const count = (test: (i: Incident) => boolean) => all.filter(test).length;
    const recent = [...all]
      .sort((a, b) => b.reported_at.localeCompare(a.reported_at))
      .slice(0, 6)
      .map((i) => ({
        incident_id: i.id,
        title: i.title,
        category: i.category,
        priority_level: i.priority as any,
        status: i.status,
        created_at: i.reported_at,
      }));
    return respond({
      data: {
        total_incidents: all.length,
        open_incidents: count((i) => ["SUBMITTED", "UNDER_REVIEW", "ASSIGNED"].includes(i.status)),
        in_progress_incidents: count((i) => i.status === "IN_PROGRESS"),
        resolved_incidents: count((i) => i.status === "RESOLVED"),
        by_priority: Object.fromEntries(
          PRIORITY_LEVELS.map((level) => [level, count((i) => i.priority === level)]),
        ) as Record<PriorityLevel, number>,
        by_category: Object.fromEntries(
          CATEGORIES.map((category) => [category, count((i) => i.category === category)]),
        ) as Record<Category, number>,
        recent_incidents: recent,
      },
    });
  },
};
