import {
  Droplets,
  Flame,
  HelpCircle,
  Construction,
  Trash2,
  Zap,
  Accessibility,
  type LucideIcon,
} from "lucide-react";

import { CATEGORY_LABELS, PRIORITY_LABELS, STATUS_LABELS } from "@/lib/labels";
import { cn } from "@/lib/utils";
import type { Category, PriorityLevel, Status } from "@/services";

const PRIORITY_STYLES: Record<PriorityLevel, string> = {
  CRITICAL: "bg-priority-critical text-primary-foreground border-priority-critical",
  HIGH: "bg-priority-high/12 text-priority-high border-priority-high/40",
  MEDIUM: "bg-priority-medium/12 text-priority-medium border-priority-medium/40",
  LOW: "bg-priority-low/10 text-priority-low border-priority-low/30",
};

export const PRIORITY_BAR: Record<PriorityLevel, string> = {
  CRITICAL: "bg-priority-critical",
  HIGH: "bg-priority-high",
  MEDIUM: "bg-priority-medium",
  LOW: "bg-priority-low",
};

export const PRIORITY_TEXT: Record<PriorityLevel, string> = {
  CRITICAL: "text-priority-critical",
  HIGH: "text-priority-high",
  MEDIUM: "text-priority-medium",
  LOW: "text-priority-low",
};

const STATUS_DOT: Record<Status, string> = {
  SUBMITTED: "bg-status-submitted",
  UNDER_REVIEW: "bg-status-review",
  ASSIGNED: "bg-status-assigned",
  IN_PROGRESS: "bg-status-progress",
  RESOLVED: "bg-status-resolved",
  CLOSED: "bg-status-resolved",
  REJECTED: "bg-destructive",
};

const STATUS_TEXT: Record<Status, string> = {
  SUBMITTED: "text-status-submitted",
  UNDER_REVIEW: "text-status-review",
  ASSIGNED: "text-status-assigned",
  IN_PROGRESS: "text-status-progress",
  RESOLVED: "text-status-resolved",
  CLOSED: "text-status-resolved",
  REJECTED: "text-destructive",
};

const CATEGORY_ICONS: Record<Category, LucideIcon> = {
  ICE: Construction,
  SNOW: Construction,
  HEATING: Flame,
  POWER: Zap,
  ACCESSIBILITY: Accessibility,
  OTHER: HelpCircle,
};

const pill =
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap";

export function PriorityBadge({ level, score }: { level: PriorityLevel; score?: number }) {
  return (
    <span className={cn(pill, PRIORITY_STYLES[level])}>
      {PRIORITY_LABELS[level]}
      {score !== undefined && <span className="font-mono opacity-80">{score}</span>}
    </span>
  );
}

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={cn(pill, "border-border bg-card", STATUS_TEXT[status])}>
      <span className={cn("size-1.5 rounded-full", STATUS_DOT[status])} />
      {STATUS_LABELS[status]}
    </span>
  );
}

export function CategoryLabel({ category, className }: { category: Category; className?: string }) {
  const Icon = CATEGORY_ICONS[category];
  return (
    <span className={cn("inline-flex items-center gap-1.5 text-sm text-foreground", className)}>
      <Icon className="size-4 shrink-0 text-muted-foreground" />
      {CATEGORY_LABELS[category]}
    </span>
  );
}

export { STATUS_DOT };