// Form checks shown before a PATCH is sent. The backend remains the authority on permissions and
// allowed status transitions; these only save a round trip for the obvious cases.
import type { Status } from "@/services";

export function validateIncidentChange(input: {
  status: Status;
  assignedTo: string | null;
  resolutionNote: string;
}): string | null {
  if ((input.status === "ASSIGNED" || input.status === "IN_PROGRESS") && !input.assignedTo) {
    return "Choose who is responsible before setting this status.";
  }
  if (input.status === "RESOLVED" && !input.resolutionNote.trim()) {
    return "Add a resolution note before marking this incident resolved.";
  }
  return null;
}

/** Picking an owner for an incident nobody has taken yet moves it to "ASSIGNED". */
export function statusAfterAssigning(current: Status, assignedTo: string | null): Status {
  if (assignedTo && (current === "SUBMITTED" || current === "UNDER_REVIEW")) return "ASSIGNED";
  return current;
}

/**
 * Assigning an owner would set the status to "ASSIGNED", which the backend rejects from
 * "SUBMITTED" (it only allows SUBMITTED -> UNDER_REVIEW or REJECTED). Until review has
 * started the picker must stay read-only; afterwards (UNDER_REVIEW) assigning works as before.
 */
export function canAssign(current: Status): boolean {
  return current !== "SUBMITTED";
}