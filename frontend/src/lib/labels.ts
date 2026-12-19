import type { Category, PriorityLevel, Severity, Status } from "@/services";

export const CATEGORY_LABELS: Record<Category, string> = {
  ICE: "Ice",
  SNOW: "Snow",
  HEATING: "Heating",
  POWER: "Power",
  ACCESSIBILITY: "Accessibility",
  OTHER: "Other",
};

export const STATUS_LABELS: Record<Status, string> = {
  SUBMITTED: "Submitted",
  UNDER_REVIEW: "Under review",
  ASSIGNED: "Assigned",
  IN_PROGRESS: "In progress",
  RESOLVED: "Resolved",
  CLOSED: "Closed",
  REJECTED: "Rejected",
};

export const PRIORITY_LABELS: Record<PriorityLevel, string> = {
  CRITICAL: "Critical",
  HIGH: "High",
  MEDIUM: "Medium",
  LOW: "Low",
};

export const SEVERITY_LABELS: Record<Severity, string> = {
  LOW: "Low",
  MEDIUM: "Medium",
  HIGH: "High",
  CRITICAL: "Critical",
};

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(iso),
  );
}

export function formatLocation(location: string): string {
  return location;
}