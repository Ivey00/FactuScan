import { apiDownload, apiRequest, organizationQuery } from "@/lib/api-client";
import type { ExportFilters, ExportFormat, ExportPreview } from "../types";

function selection(org: string, filters: ExportFilters) {
  const params = new URLSearchParams(organizationQuery(org));
  if (filters.client) params.set("client_folder_id", filters.client);
  if (filters.from) params.set("uploaded_from", filters.from);
  if (filters.to) params.set("uploaded_to", filters.to);
  return params.toString();
}
export const exportsApi = {
  preview: (org: string, filters: ExportFilters) => apiRequest<ExportPreview>(`/exports/preview?${selection(org, filters)}`),
  download: (org: string, filters: ExportFilters, format: ExportFormat) => apiDownload(`/exports/invoices.${format}?${selection(org, filters)}`),
};
