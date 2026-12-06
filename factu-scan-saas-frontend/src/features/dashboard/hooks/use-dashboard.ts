"use client";

import { useQuery } from "@tanstack/react-query";
import { apiRequest, organizationQuery } from "@/lib/api-client";
import type { DashboardStatistics } from "@/types/api";

export type DashboardFilters = { period: DashboardStatistics["period"]; client: string };

export function useDashboard(organizationId: string, filters: DashboardFilters) {
  return useQuery({
    queryKey: ["dashboard-statistics", organizationId, filters],
    queryFn: ({ signal }) => {
      const query = new URLSearchParams(organizationQuery(organizationId));
      query.set("period", filters.period);
      if (filters.client) query.set("client_folder_id", filters.client);
      return apiRequest<DashboardStatistics>(`/dashboard/statistics?${query}`, { signal });
    },
    staleTime: 15_000,
    refetchInterval: 30_000,
    refetchIntervalInBackground: false,
  });
}
