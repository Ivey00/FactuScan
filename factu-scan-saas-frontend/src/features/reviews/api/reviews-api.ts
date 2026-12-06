import { apiRequest, organizationQuery } from "@/lib/api-client";
import type { InvoicePage } from "@/types/api";
import type { CorrectionRequest, ReviewAction, ReviewHistory, ReviewView } from "../types";

const path = (org: string, id: string, action: string) => `/invoices/${id}/${action}?${organizationQuery(org)}`;
export const reviewsApi = {
  view: (org: string, id: string) => apiRequest<ReviewView>(path(org, id, "review")),
  duplicates: (org: string, id: string, page: number) => apiRequest<InvoicePage>(`${path(org, id, "duplicates")}&page=${page}&page_size=5`),
  history: (org: string, id: string, page: number) => apiRequest<ReviewHistory>(`${path(org, id, "corrections")}&page=${page}&page_size=10`),
  save: (org: string, id: string, body: CorrectionRequest) => apiRequest<ReviewView>(path(org, id, "corrections"), { method: "POST", body: JSON.stringify(body) }),
  action: (org: string, id: string, action: ReviewAction, revision: number, reason?: string) => apiRequest<ReviewView>(path(org, id, action), { method: "POST", body: JSON.stringify({ revision, reason }) }),
  queue: (org: string, page: number, client: string) => apiRequest<InvoicePage>(`/reviews/queue?${organizationQuery(org)}&page=${page}${client ? `&client_folder_id=${encodeURIComponent(client)}` : ""}`),
};
