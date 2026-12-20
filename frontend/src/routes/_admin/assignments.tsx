import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";
import { toast } from "sonner";

import { AssigneeSelect } from "@/components/frostline/AssigneeSelect";
import { PriorityBadge, StatusBadge } from "@/components/frostline/badges";
import { EmptyState, ErrorState, PageHeader, errorMessage } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ADMINISTRATORS } from "@/config/administrators";
import { statusAfterAssigning, canAssign } from "@/lib/incident-rules";
import { formatLocation } from "@/lib/labels";
import type { IncidentListItem, UpdateIncidentPayload, Status } from "@/services";
import { incidentsQuery, useUpdateIncident } from "@/services/queries";

export const Route = createFileRoute("/_admin/assignments")({
  head: () => ({
    meta: [
      { title: "Assignments — Frostline" },
      { name: "description", content: "Assign open winter incidents and move them through to resolution." },
      { property: "og:title", content: "Assignments — Frostline" },
      { property: "og:description", content: "Assign open winter incidents and track who is working on what." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: AssignmentsPage,
});

function AssignmentsPage() {
  const query = useQuery(incidentsQuery({ limit: 100 }));

  return (
    <>
      <PageHeader
        title="Assignments"
        description="Give open incidents an owner and move work forward. Highest priority first."
      />
      {query.isPending ? (
        <div className="space-y-3" aria-busy="true" aria-label="Loading assignments">
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-24 rounded-xl" />
          ))}
        </div>
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <Board incidents={query.data.incidents} />
      )}
    </>
  );
}

function Board({ incidents }: { incidents: IncidentListItem[] }) {
  const active = incidents
    .filter((i) => i.status !== "RESOLVED" && i.status !== "CLOSED" && i.status !== "REJECTED")
    .sort((a, b) => b.priority_score - a.priority_score);
  const unassigned = active.filter((i) => !i.assigned_to);
  const assigned = active.filter((i) => i.assigned_to);

  if (active.length === 0) {
    return (
      <div className="panel">
        <EmptyState title="Nothing to assign" description="Every incident has been resolved." />
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <section>
        <h2 className="mb-3 flex items-center gap-2 text-base font-semibold">
          Needs an owner
          <span className="rounded-full bg-priority-high/12 px-2 py-0.5 text-xs font-medium text-priority-high">
            {unassigned.length}
          </span>
        </h2>
        {unassigned.length === 0 ? (
          <div className="panel">
            <EmptyState title="All caught up" description="Every open incident has someone responsible." />
          </div>
        ) : (
          <ul className="space-y-3">
            {unassigned.map((incident) => (
              <AssignmentRow key={incident.id} incident={incident} />
            ))}
          </ul>
        )}
      </section>

      <section>
        <h2 className="mb-3 text-base font-semibold">In hand, by administrator</h2>
        <div className="grid gap-4 xl:grid-cols-2">
          {ADMINISTRATORS.map((admin) => {
            const mine = assigned.filter((i) => i.assigned_to === admin.id);
            return (
              <div key={admin.id} className="panel">
                <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{admin.name}</p>
                    <p className="truncate text-xs text-muted-foreground">{admin.team}</p>
                  </div>
                  <span className="shrink-0 text-xs text-muted-foreground">{mine.length} active</span>
                </div>
                {mine.length === 0 ? (
                  <p className="px-4 py-4 text-sm text-muted-foreground">Nothing assigned.</p>
                ) : (
                  <ul className="divide-y divide-border">
                    {mine.map((incident) => (
                      <AssignmentRow key={incident.id} incident={incident} compact />
                    ))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}

function AssignmentRow({ incident, compact = false }: { incident: IncidentListItem; compact?: boolean }) {
  const update = useUpdateIncident();

  function send(payload: UpdateIncidentPayload, success: string) {
    update.mutate(
      { incidentId: incident.id, payload },
      {
        onSuccess: () => toast.success(success),
        onError: (error) => toast.error(errorMessage(error)),
      },
    );
  }

  function assign(next: string | null) {
    const payload: UpdateIncidentPayload = { assignee: next };
    const status = next
      ? statusAfterAssigning(incident.status, next)
      : incident.status === "ASSIGNED" || incident.status === "IN_PROGRESS"
        ? "UNDER_REVIEW"
        : incident.status;
    if (status !== incident.status) payload.status = status;
    send(payload, next ? "Incident assigned" : "Assignment removed");
  }

  return (
    <li className={compact ? "px-4 py-3" : "panel px-4 py-3.5"}>
      <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_auto] md:items-center">
        <div className="min-w-0">
          <Link
            to="/incidents/$incidentId"
            params={{ incidentId: incident.id }}
            className="block truncate text-sm font-medium hover:underline"
          >
            {incident.title}
          </Link>
          <p className="mt-0.5 truncate text-xs text-muted-foreground">
            <span className="font-mono">{incident.id}</span> · {formatLocation(incident.location)}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <PriorityBadge level={incident.priority} score={incident.priority_score} />
            <StatusBadge status={incident.status} />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <AssigneeSelect
            value={incident.assigned_to}
            onChange={assign}
            disabled={update.isPending || !canAssign(incident.status)}
            className="w-full sm:w-56"
          />
          {incident.status === "SUBMITTED" && (
            <p className="w-full text-xs text-muted-foreground">
              Start review first, then assign an administrator.
            </p>
          )}
          {incident.status === "SUBMITTED" && (
            <Button
              variant="outline"
              size="sm"
              disabled={update.isPending}
              onClick={() => send({ status: "UNDER_REVIEW" }, "Marked as under review")}
            >
              Start review
            </Button>
          )}
          {incident.status === "ASSIGNED" && (
            <Button
              variant="outline"
              size="sm"
              disabled={update.isPending}
              onClick={() => send({ status: "IN_PROGRESS" }, "Work started")}
            >
              Start work
            </Button>
          )}
          {incident.status === "IN_PROGRESS" && (
            <Button asChild variant="outline" size="sm">
              <Link to="/incidents/$incidentId" params={{ incidentId: incident.id }}>
                Resolve
                <ArrowRight />
              </Link>
            </Button>
          )}
        </div>
      </div>
    </li>
  );
}