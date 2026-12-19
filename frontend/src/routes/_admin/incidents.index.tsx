import { useQuery } from "@tanstack/react-query";
import { createFileRoute, Link } from "@tanstack/react-router";
import { formatDistanceToNow } from "date-fns";
import { Loader2, Search, X } from "lucide-react";
import { useEffect, useState } from "react";

import { CategoryLabel, PriorityBadge, StatusBadge } from "@/components/frostline/badges";
import { EmptyState, ErrorState, PageHeader } from "@/components/frostline/states";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { administratorName } from "@/config/administrators";
import { CATEGORY_LABELS, PRIORITY_LABELS, STATUS_LABELS, formatLocation } from "@/lib/labels";
import {
  CATEGORIES,
  PRIORITY_LEVELS,
  STATUSES,
  type Category,
  type PriorityLevel,
  type Status,
} from "@/services";
import { incidentsQuery } from "@/services/queries";

interface IncidentSearch {
  q?: string | undefined;
  status?: string | undefined;
  priority?: PriorityLevel | undefined;
  category?: Category | undefined;
  limit?: number | undefined;
  offset?: number | undefined;
}

function oneOf<T extends string>(allowed: readonly T[], value: unknown): T | undefined {
  return allowed.find((item) => item === value);
}

export const Route = createFileRoute("/_admin/incidents/")({
  validateSearch: (search: Record<string, unknown>): IncidentSearch => {
    const q = typeof search["q"] === "string" && search["q"] ? search["q"] : undefined;
    const status = typeof search["status"] === "string" ? search["status"] : undefined;
    const priority = oneOf(PRIORITY_LEVELS, search["priority"]);
    const category = oneOf(CATEGORIES, search["category"]);
    return {
      ...(q ? { q } : {}),
      ...(status ? { status } : {}),
      ...(priority ? { priority } : {}),
      ...(category ? { category } : {}),
    };
  },
  head: () => ({
    meta: [
      { title: "Incidents — Frostline" },
      { name: "description", content: "Search and filter campus winter incidents by status, priority and category." },
      { property: "og:title", content: "Incidents — Frostline" },
      { property: "og:description", content: "Search and filter campus winter incidents." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: IncidentsPage,
});

const ALL = "__all__";

function FilterSelect<T extends string>({
  label,
  value,
  options,
  labels,
  onChange,
}: {
  label: string;
  value: T | undefined;
  options: readonly T[];
  labels: Record<T, string>;
  onChange: (value: T | undefined) => void;
}) {
  return (
    <Select
      value={value ?? ALL}
      onValueChange={(next) => onChange(next === ALL ? undefined : (next as T))}
    >
      <SelectTrigger aria-label={label} className="w-full sm:w-40">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={ALL}>All {label.toLowerCase()}</SelectItem>
        {options.map((option) => (
          <SelectItem key={option} value={option}>
            {labels[option]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}

function IncidentsPage() {
  const search = Route.useSearch();
  const navigate = Route.useNavigate();
  const [text, setText] = useState(search.q ?? "");

  function setFilter(patch: IncidentSearch) {
    void navigate({ to: ".", search: (prev: any) => ({ ...prev, ...patch }), replace: true });
  }

  useEffect(() => {
    const handle = setTimeout(() => {
      const q = text.trim() || undefined;
      if (q !== search.q) {
        void navigate({ to: ".", search: (prev: any) => ({ ...prev, q }), replace: true });
      }
    }, 300);
    return () => clearTimeout(handle);
  }, [text, search.q, navigate]);

  const query = useQuery(incidentsQuery(search));
  const incidents = query.data?.incidents ?? [];
  const hasFilters = Boolean(search.q || search.status || search.priority || search.category);

  function clearFilters() {
    setText("");
    void navigate({ to: ".", search: {}, replace: true });
  }

  return (
    <>
      <PageHeader title="Incidents" description="Every report, newest first." />

      <div className="panel mb-4 grid gap-3 p-3 sm:flex sm:flex-wrap sm:items-center">
        <div className="relative min-w-0 sm:flex-1 sm:basis-56">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="search"
            aria-label="Search incidents"
            placeholder="Search by title, building or reference"
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="pl-9"
          />
        </div>
        <div className="grid grid-cols-1 gap-3 sm:flex">
          <FilterSelect label="Statuses" value={search.status} options={STATUSES} labels={STATUS_LABELS} onChange={(status) => setFilter({ status })} />
          <FilterSelect label="Priorities" value={search.priority} options={PRIORITY_LEVELS} labels={PRIORITY_LABELS} onChange={(priority) => setFilter({ priority })} />
          <FilterSelect label="Categories" value={search.category} options={CATEGORIES} labels={CATEGORY_LABELS} onChange={(category) => setFilter({ category })} />
        </div>
        {hasFilters && (
          <Button variant="ghost" size="sm" onClick={clearFilters}>
            <X />
            Clear
          </Button>
        )}
      </div>

      {query.isPending ? (
        <div className="space-y-2" aria-busy="true" aria-label="Loading incidents">
          {Array.from({ length: 6 }, (_, i) => (
            <Skeleton key={i} className="h-16 rounded-xl" />
          ))}
        </div>
      ) : query.isError ? (
        <ErrorState error={query.error} onRetry={() => void query.refetch()} />
      ) : incidents.length === 0 ? (
        <div className="panel">
          <EmptyState
            title={hasFilters ? "No incidents match these filters" : "No incidents yet"}
            description={
              hasFilters
                ? "Try a different search or remove a filter."
                : "Reports will appear here as soon as campus members submit them."
            }
            action={
              hasFilters ? (
                <Button variant="outline" size="sm" onClick={clearFilters}>
                  Clear filters
                </Button>
              ) : undefined
            }
          />
        </div>
      ) : (
        <>
          <div className="panel overflow-hidden">
            <div className="hidden grid-cols-[minmax(0,2.4fr)_minmax(0,1fr)_auto_minmax(0,1fr)_minmax(0,1.1fr)] gap-4 border-b border-border bg-muted/60 px-5 py-2.5 text-xs font-medium tracking-wide text-muted-foreground uppercase md:grid">
              <span>Incident</span>
              <span>Category</span>
              <span className="w-28">Priority</span>
              <span>Status</span>
              <span>Assigned to</span>
            </div>
            <ul className="divide-y divide-border">
              {incidents.map((incident) => (
                <li key={incident.id}>
                  <Link
                    to="/incidents/$incidentId"
                    params={{ incidentId: incident.id }}
                    className="grid gap-2 px-4 py-3.5 transition-colors hover:bg-muted/60 md:grid-cols-[minmax(0,2.4fr)_minmax(0,1fr)_auto_minmax(0,1fr)_minmax(0,1.1fr)] md:items-center md:gap-4 md:px-5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">{incident.title}</p>
                      <p className="mt-0.5 truncate text-xs text-muted-foreground">
                        <span className="font-mono">{incident.id}</span> ·{" "}
                        {formatLocation(incident.location)} ·{" "}
                        {formatDistanceToNow(new Date(incident.reported_at), { addSuffix: true })}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 md:contents">
                      <CategoryLabel category={incident.category} />
                      <span className="md:w-28">
                        <PriorityBadge level={incident.priority} score={incident.priority_score} />
                      </span>
                      <span>
                        <StatusBadge status={incident.status} />
                      </span>
                      <span className="truncate text-sm text-muted-foreground">
                        {administratorName(incident.assigned_to)}
                      </span>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
          <div className="mt-4 flex flex-col items-center gap-3">
            <p className="text-xs text-muted-foreground">
              Showing {incidents.length} incident{incidents.length === 1 ? "" : "s"} of {query.data?.total ?? 0}
            </p>
            {((search.offset ?? 0) + (search.limit ?? 20)) < (query.data?.total ?? 0) && (
              <Button variant="outline" onClick={() => setFilter({ offset: (search.offset ?? 0) + (search.limit ?? 20) })} disabled={query.isPending}>
                {query.isPending && <Loader2 className="animate-spin" />}
                Load more
              </Button>
            )}
          </div>
        </>
      )}
    </>
  );
}