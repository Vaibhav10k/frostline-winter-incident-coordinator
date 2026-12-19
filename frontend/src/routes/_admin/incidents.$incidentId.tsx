import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowLeft, Copy, Sparkles, UserRound } from "lucide-react";

import {
  CategoryLabel,
  PRIORITY_BAR,
  PRIORITY_TEXT,
  PriorityBadge,
  STATUS_DOT,
  StatusBadge,
} from "@/components/frostline/badges";
import { ManagePanel } from "@/components/frostline/ManagePanel";
import { EmptyState, ErrorState } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { ADMINISTRATORS, administratorName } from "@/config/administrators";
import {
  PRIORITY_LABELS,
  SEVERITY_LABELS,
  STATUS_LABELS,
  formatDateTime,
  formatLocation,
} from "@/lib/labels";
import { cn } from "@/lib/utils";
import { ApiError, type Incident, type HistoryEntry } from "@/services";
import { duplicatesQuery, incidentQuery, incidentHistoryQuery } from "@/services/queries";

export const Route = createFileRoute("/_admin/incidents/$incidentId")({
  head: ({ params }) => ({
    meta: [
      { title: `Incident ${params.incidentId} — Frostline` },
      { name: "description", content: "Incident details, priority, duplicates, assignment and history." },
      { name: "robots", content: "noindex" },
      { property: "og:title", content: `Incident ${params.incidentId} — Frostline` },
      { property: "og:description", content: "Incident details, priority, assignment and history." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: IncidentDetailPage,
});

function BackLink() {
  return (
    <Link
      to="/incidents"
      className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      All incidents
    </Link>
  );
}

function IncidentDetailPage() {
  const { incidentId } = Route.useParams();
  const query = useQuery(incidentQuery(incidentId));

  if (query.isPending) {
    return (
      <div aria-busy="true" aria-label="Loading incident">
        <BackLink />
        <Skeleton className="h-10 w-2/3" />
        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
          <div className="space-y-6">
            <Skeleton className="h-40 rounded-xl" />
            <Skeleton className="h-56 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
          <Skeleton className="h-80 rounded-xl" />
        </div>
      </div>
    );
  }

  if (query.isError) {
    const missing = query.error instanceof ApiError && query.error.status === 404;
    return (
      <>
        <BackLink />
        {missing ? (
          <div className="panel">
            <EmptyState
              title="Incident not found"
              description={`There is no incident with the reference ${incidentId}.`}
              action={
                <Button asChild size="sm">
                  <Link to="/incidents">Back to incidents</Link>
                </Button>
              }
            />
          </div>
        ) : (
          <ErrorState error={query.error} onRetry={() => void query.refetch()} />
        )}
      </>
    );
  }

  return <IncidentDetail incident={query.data} />;
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium tracking-wide text-muted-foreground uppercase">{label}</dt>
      <dd className="mt-1 text-sm">{children}</dd>
    </div>
  );
}

function IncidentDetail({ incident }: { incident: Incident }) {
  const assignee = ADMINISTRATORS.find((a) => a.id === incident.assigned_to);
  const historyQuery = useQuery(incidentHistoryQuery(incident.id));
  const history = historyQuery.data ?? [];

  return (
    <>
      <BackLink />
      <div className="mb-6">
        <p className="font-mono text-xs text-muted-foreground">{incident.id}</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">{incident.title}</h1>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <PriorityBadge level={incident.priority} score={incident.priority_score} />
          <StatusBadge status={incident.status} />
          <span className="text-sm text-muted-foreground">
            Reported {formatDateTime(incident.reported_at)}
          </span>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <div className="min-w-0 space-y-6">
          <section className="panel p-5">
            <h2 className="text-base font-semibold">Original complaint</h2>
            <blockquote className="mt-3 border-l-2 border-frost pl-4 text-sm/6 text-foreground">
              {incident.description}
            </blockquote>
            {incident.reporter_name && (
              <p className="mt-3 text-xs text-muted-foreground">
                Reporter <span className="font-mono">{incident.reporter_name}</span>
              </p>
            )}
          </section>

          <section className="panel p-5">
            <div className="flex items-center gap-2">
              <Sparkles className="size-4 text-primary" />
              <h2 className="text-base font-semibold">AI-extracted information</h2>
            </div>
            <dl className="mt-4 grid gap-4 sm:grid-cols-2">
              <Field label="Title">{incident.title}</Field>
              <Field label="Category">
                <CategoryLabel category={incident.category} />
              </Field>
              <Field label="Location">{formatLocation(incident.location)}</Field>
              <Field label="AI extracted">{incident.ai_extracted ? "Yes" : "No"}</Field>
              {incident.ai_extracted && (
                <>
                  <Field label="AI provider">
                    <span className="font-mono">{incident.ai_provider ?? "Unknown"}</span>
                  </Field>
                  <Field label="Confidence">
                    {Math.round(incident.ai_confidence * 100)}%
                  </Field>
                </>
              )}
            </dl>
          </section>

          <section className="panel p-5">
            <h2 className="text-base font-semibold">Priority</h2>
            <div className="mt-4 flex items-end gap-3">
              <p className={cn("font-display text-4xl font-semibold tabular-nums", PRIORITY_TEXT[incident.priority])}>
                {incident.priority_score}
              </p>
              <p className="pb-1 text-sm text-muted-foreground">
                out of 100 · {PRIORITY_LABELS[incident.priority]} priority
              </p>
            </div>
            <div
              className="mt-3 h-2 overflow-hidden rounded-full bg-muted"
              role="meter"
              aria-label="Priority score"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={incident.priority_score}
            >
              <div
                className={cn("h-full rounded-full", PRIORITY_BAR[incident.priority])}
                style={{ width: `${incident.priority_score}%` }}
              />
            </div>
            <h3 className="mt-5 text-sm font-semibold">Why this score</h3>
            {incident.priority_reasons.length === 0 ? (
              <p className="mt-1 text-sm text-muted-foreground">No reasons were provided.</p>
            ) : (
              <ul className="mt-2 space-y-1.5 text-sm">
                {incident.priority_reasons.map((reason) => (
                  <li key={reason} className="grid grid-cols-[auto_minmax(0,1fr)] gap-2">
                    <span className={cn("mt-2 size-1.5 rounded-full", PRIORITY_BAR[incident.priority])} />
                    {reason}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <DuplicatesSection incidentId={incident.id} />

          <section className="panel p-5">
            <h2 className="text-base font-semibold">History</h2>
            {history.length === 0 ? (
              <p className="mt-3 text-sm text-muted-foreground">No changes recorded yet.</p>
            ) : (
              <ol className="mt-4 space-y-5">
                {history.map((entry: HistoryEntry, index) => (
                  <li key={`${entry.changed_at}-${index}`} className="grid grid-cols-[auto_minmax(0,1fr)] gap-3">
                    <span className={cn("mt-1.5 size-2.5 rounded-full", STATUS_DOT[entry.to_status])} />
                    <div>
                      <p className="text-sm font-medium">{STATUS_LABELS[entry.to_status]}</p>
                      {entry.note && <p className="mt-0.5 text-sm text-muted-foreground">{entry.note}</p>}
                      <p className="mt-1 text-xs text-muted-foreground">
                        {entry.changed_by === "system" ? "Frostline" : administratorName(entry.changed_by)} ·{" "}
                        {formatDateTime(entry.changed_at)}
                      </p>
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>

        <div className="space-y-6 lg:sticky lg:top-6 lg:self-start">
          <section className="panel p-5">
            <h2 className="text-base font-semibold">Assigned administrator</h2>
            <div className="mt-3 grid grid-cols-[auto_minmax(0,1fr)] items-center gap-3">
              <span className="flex size-10 items-center justify-center rounded-full bg-accent text-accent-foreground">
                <UserRound className="size-5" />
              </span>
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{administratorName(incident.assigned_to)}</p>
                <p className="truncate text-xs text-muted-foreground">
                  {assignee?.team ?? (incident.assigned_to ? "Administrator" : "Nobody is responsible yet")}
                </p>
              </div>
            </div>
          </section>

          <ManagePanel key={incident.updated_at} incident={incident} />

          <section className="panel p-5">
            <h2 className="text-base font-semibold">Resolution notes</h2>
            {incident.resolution_note ? (
              <>
                <p className="mt-3 text-sm/6">{incident.resolution_note}</p>
                {incident.resolved_at && (
                  <p className="mt-2 text-xs text-muted-foreground">
                    Resolved {formatDateTime(incident.resolved_at)}
                  </p>
                )}
              </>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">
                Not resolved yet. A note is added when the incident is marked resolved.
              </p>
            )}
          </section>
        </div>
      </div>
    </>
  );
}

function DuplicatesSection({ incidentId }: { incidentId: string }) {
  const query = useQuery(duplicatesQuery(incidentId));
  return (
    <section className="panel p-5">
      <div className="flex items-center gap-2">
        <Copy className="size-4 text-primary" />
        <h2 className="text-base font-semibold">Possible duplicate reports</h2>
      </div>
      <p className="mt-1 text-xs text-muted-foreground">
        Suggestions for your review. Nothing is merged or removed automatically.
      </p>
      {query.isPending ? (
        <div className="mt-4 space-y-2" aria-busy="true">
          <Skeleton className="h-14" />
          <Skeleton className="h-14" />
        </div>
      ) : query.isError ? (
        <p role="alert" className="mt-4 text-sm text-destructive">
          Could not check for duplicates.{" "}
          <button className="font-medium underline" onClick={() => void query.refetch()}>
            Try again
          </button>
        </p>
      ) : query.data.length === 0 ? (
        <p className="mt-4 text-sm text-muted-foreground">No similar reports found.</p>
      ) : (
        <ul className="mt-4 divide-y divide-border rounded-lg border border-border">
          {query.data.map((match) => (
            <li key={match.incident_id}>
              <Link
                to="/incidents/$incidentId"
                params={{ incidentId: match.incident_id }}
                className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-4 py-3 transition-colors hover:bg-muted/60"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium">{match.title}</p>
                  <p className="mt-0.5 truncate text-xs text-muted-foreground">
                    <span className="font-mono">{match.incident_id}</span> · {match.reason}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <span className="text-sm font-semibold tabular-nums">
                    {Math.round(match.similarity_score * 100)}% similar
                  </span>
                  <StatusBadge status={match.status} />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}