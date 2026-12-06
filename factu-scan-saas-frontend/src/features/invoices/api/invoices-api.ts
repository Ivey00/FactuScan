import { apiRequest, apiUpload, apiUrl, organizationQuery } from "@/lib/api-client";
import type { InvoiceDetail, InvoiceFilters, InvoicePage, InvoiceView, UsageView } from "../types";
import type { InvoiceUpdateRequest, ReasonRequest } from "@/types/api";

export const invoicesApi = {
  list: (organizationId: string, filters: InvoiceFilters) => {
    const params = new URLSearchParams({ organization_id: organizationId, page: String(filters.page), page_size: "10", search: filters.search });
    if (filters.status) params.set("status", filters.status);
    if (filters.client) params.set("client_folder_id", filters.client);
    return apiRequest<InvoicePage>(`/invoices?${params}`);
  },
  detail: (organizationId: string, id: string) => apiRequest<InvoiceDetail>(`/invoices/${id}?${organizationQuery(organizationId)}`),
  update: (organizationId: string, id: string, body: InvoiceUpdateRequest) => apiRequest<InvoiceDetail>(`/invoices/${id}?${organizationQuery(organizationId)}`, { method: "PATCH", body: JSON.stringify(body) }),
  remove: (organizationId: string, id: string, body: ReasonRequest) => apiRequest<void>(`/invoices/${id}?${organizationQuery(organizationId)}`, { method: "DELETE", body: JSON.stringify(body) }),
  retry: (organizationId: string, id: string) => apiRequest<InvoiceDetail>(`/invoices/${id}/retry?${organizationQuery(organizationId)}`, { method: "POST" }),
  reprocess: (organizationId: string, id: string) => apiRequest<InvoiceDetail>(`/invoices/${id}/reprocess?${organizationQuery(organizationId)}`, { method: "POST" }),
  upload: (organizationId: string, clientId: string, file: File, onProgress?: (percent: number) => void) => {
    const body = new FormData();
    body.set("client_folder_id", clientId);
    body.set("file", file);
    return apiUpload<InvoiceView>(`/invoices?${organizationQuery(organizationId)}`, body, onProgress);
  },
  usage: (organizationId: string) => apiRequest<UsageView>(`/usage?${organizationQuery(organizationId)}`),
  fileUrl: (organizationId: string, id: string, download = false) => apiUrl(`/invoices/${id}/file?${organizationQuery(organizationId)}&download=${download}`),
};
