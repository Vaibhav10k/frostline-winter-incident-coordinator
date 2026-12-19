// React Query bindings for the service layer. Screens use these and never call fetch themselves.
import { infiniteQueryOptions, queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { frostlineService } from "./index";
import type { CreateIncidentPayload, ListIncidentsFilters, UpdateIncidentPayload } from "./types";

export const incidentsQuery = (filters: ListIncidentsFilters = {}) =>
  queryOptions({
    queryKey: ["incidents", "list", filters],
    queryFn: () => frostlineService.listIncidents(filters),
  });

export const INCIDENTS_PAGE_SIZE = 20;

export const incidentsPagedQuery = (filters: ListIncidentsFilters = {}) =>
  infiniteQueryOptions({
    queryKey: ["incidents", "paged", filters],
    queryFn: ({ pageParam }) =>
      frostlineService.listIncidents({ ...filters, limit: INCIDENTS_PAGE_SIZE, offset: pageParam ?? 0 }),
    initialPageParam: 0,
    getNextPageParam: (lastPage, allPages) => {
      const nextOffset = allPages.length * INCIDENTS_PAGE_SIZE;
      if (nextOffset >= lastPage.total) return undefined;
      return nextOffset;
    },
  });

export const incidentQuery = (incidentId: string) =>
  queryOptions({
    queryKey: ["incidents", "detail", incidentId],
    queryFn: async () => (await frostlineService.getIncident(incidentId)).data,
    retry: false,
  });

export const incidentHistoryQuery = (incidentId: string) =>
  queryOptions({
    queryKey: ["incidents", "history", incidentId],
    queryFn: async () => (await frostlineService.getIncidentHistory(incidentId)).history,
    retry: false,
  });

export const duplicatesQuery = (incidentId: string) =>
  queryOptions({
    queryKey: ["incidents", "duplicates", incidentId],
    queryFn: async () => (await frostlineService.getIncidentDuplicates(incidentId)).data.matches,
    retry: false,
  });

export const dashboardQuery = () =>
  queryOptions({
    queryKey: ["dashboard"],
    queryFn: async () => (await frostlineService.getDashboardSummary()).data,
  });

export function useCreateIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload: CreateIncidentPayload) =>
      (await frostlineService.createIncident(payload)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useUpdateIncident() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (vars: { incidentId: string; payload: UpdateIncidentPayload }) =>
      (await frostlineService.updateIncident(vars.incidentId, vars.payload)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["incidents"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
