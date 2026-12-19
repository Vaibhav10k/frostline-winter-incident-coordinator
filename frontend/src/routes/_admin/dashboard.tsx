import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { formatDistanceToNow } from "date-fns";
import { AlertOctagon, CheckCircle2, CircleDot, Layers, Wrench, type LucideIcon } from "lucide-react";

import { CategoryLabel, PRIORITY_BAR, PriorityBadge, StatusBadge } from "@/components/frostline/badges";
import { EmptyState, ErrorState, PageHeader } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { CATEGORY_LABELS, PRIORITY_LABELS, formatLocation } from "@/lib/labels";
import { cn } from "@/lib/utils";
import { CATEGORIES, PRIORITY_LEVELS, type DashboardSummary } from "@/services";
import { dashboardQuery } from "@/services/queries";

export const Route = createFileRoute("/_admin/dashboard")({
  head: () => ({
    meta: [
      { title: "Dashboard — Frostline" },
      { name: "description", content: "Live overview of campus winter incidents by priority, category and status." },
      { property: "og:title", content: "Dashboard — Frostline" },
      { property: "og:description", content: "Live overview of campus winter incidents." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: DashboardPage,
});

function DashboardPage() {
  const query = useQuery(dashboardQuery());

  return (
    <>
      <PageHeader
        title="Dashboard"
        description="Where campus winter incidents stand right now."
        actions={
          <Button asChild variant="outline" size="sm">
            <Link to="/incidents">View all incidents</Link>
          </Button>
        }
      />
      {query.isPending ? (
        <DashboardSkeleton />
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <DashboardContent summary={query.data} />
      )}
    </>
  );
}

function StatCard({
  label,
  value,
  icon: Icon,
  hint,
  tone,
}: {
  label: string;
  value: number;
  icon: LucideIcon;
  hint: string;
  tone: string;
}) {
  return (
    <div className="panel p-4 sm:p-5">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-medium text-muted-foreground">{label}</p>
        <Icon className={cn("size-4 shrink-0", tone)} />
      </div>
      <p className="mt-2 font-display text-3xl font-semibold tabular-nums">{value}</p>
      <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
    </div>
  );
}

function BreakdownRow({
  label,
  count,
  total,
  barClass,
}: {
  label: React.ReactNode;
  count: number;
  total: number;
  barClass: string;
}) {
  const percent = total > 0 ? Math.round((count / total) * 100) : 0;
  return (
    <li>
      <div className="flex items-center justify-between gap-3 text-sm">
        <span className="min-w-0">{label}</span>
        <span className="shrink-0 tabular-nums text-muted-foreground">
          <span className="font-medium text-foreground">{count}</span> · {percent}%
        </span>
      </div>
      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted">
        <div className={cn("h-full rounded-full", barClass)} style={{ width: `${percent}%` }} />
      </div>
    </li>
  );
}

function DashboardContent({ summary }: { summary: DashboardSummary }) {
  const total = summary.total_incidents;
  const urgent = (summary.by_priority.CRITICAL ?? 0) + (summary.by_priority.HIGH ?? 0);
  const statusRows = [
    { label: "Open", count: summary.open_incidents, bar: "bg-status-assigned" },
    { label: "In progress", count: summary.in_progress_incidents, bar: "bg-status-progress" },
    { label: "Resolved", count: summary.resolved_incidents, bar: "bg-status-resolved" },
  ];

  if (total === 0) {
    return (
      <div className="panel">
        <EmptyState
          title="No incidents yet"
          description="Reports will appear here as soon as campus members submit them."
          action={
            <Button asChild size="sm">
              <Link to="/">Open the report form</Link>
            </Button>
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-5">
        <StatCard label="Total reported" value={total} icon={Layers} hint="All incidents" tone="text-primary" />
        <StatCard
          label="Critical & high"
          value={urgent}
          icon={AlertOctagon}
          hint={`${summary.by_priority.CRITICAL ?? 0} critical · ${summary.by_priority.HIGH ?? 0} high`}
          tone="text-priority-critical"
        />
        <StatCard label="Open" value={summary.open_incidents} icon={CircleDot} hint="Waiting to be worked on" tone="text-status-assigned" />
        <StatCard label="In progress" value={summary.in_progress_incidents} icon={Wrench} hint="Being worked on now" tone="text-status-progress" />
        <StatCard label="Resolved" value={summary.resolved_incidents} icon={CheckCircle2} hint="Closed with a note" tone="text-status-resolved" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <section className="panel p-5">
          <h2 className="text-base font-semibold">By priority</h2>
          <ul className="mt-4 space-y-4">
            {PRIORITY_LEVELS.map((level) => (
              <BreakdownRow
                key={level}
                label={PRIORITY_LABELS[level]}
                count={summary.by_priority[level] ?? 0}
                total={total}
                barClass={PRIORITY_BAR[level]}
              />
            ))}
          </ul>
        </section>
        <section className="panel p-5">
          <h2 className="text-base font-semibold">By status</h2>
          <ul className="mt-4 space-y-4">
            {statusRows.map((row) => (
              <BreakdownRow key={row.label} label={row.label} count={row.count} total={total} barClass={row.bar} />
            ))}
          </ul>
        </section>
        <section className="panel p-5">
          <h2 className="text-base font-semibold">By category</h2>
          <ul className="mt-4 space-y-4">
            {CATEGORIES.map((category) => (
              <BreakdownRow
                key={category}
                label={CATEGORY_LABELS[category]}
                count={summary.by_category[category] ?? 0}
                total={total}
                barClass="bg-primary"
              />
            ))}
          </ul>
        </section>
      </div>

      <section className="panel">
        <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-4">
          <h2 className="text-base font-semibold">Recent incidents</h2>
          <Link to="/incidents" className="text-sm font-medium text-primary hover:underline">
            See all
          </Link>
        </div>
        {summary.recent_incidents.length === 0 ? (
          <EmptyState title="Nothing recent" description="New reports will show up here." />
        ) : (
          <ul className="divide-y divide-border">
            {summary.recent_incidents.map((incident) => (
              <li key={incident.id}>
                <Link
                  to="/incidents/$incidentId"
                  params={{ incidentId: incident.id }}
                  className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-3 px-5 py-3.5 transition-colors hover:bg-muted/60"
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{incident.title}</p>
                    <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
                      <span className="font-mono">{incident.id}</span>
                      <CategoryLabel category={incident.category} className="text-xs text-muted-foreground" />
                      <span className="truncate">{formatLocation(incident.location)}</span>
                      <span>{formatDistanceToNow(new Date(incident.reported_at), { addSuffix: true })}</span>
                    </p>
                  </div>
                  <div className="flex flex-col items-end gap-1.5 sm:flex-row sm:items-center">
                    <PriorityBadge level={incident.priority} score={incident.priority_score} />
                    <StatusBadge status={incident.status} />
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading dashboard">
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-5">
        {Array.from({ length: 5 }, (_, i) => (
          <Skeleton key={i} className="h-28 rounded-xl" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-3">
        {Array.from({ length: 3 }, (_, i) => (
          <Skeleton key={i} className="h-56 rounded-xl" />
        ))}
      </div>
      <Skeleton className="h-72 rounded-xl" />
    </div>
  );
}