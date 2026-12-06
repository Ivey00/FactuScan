import { apiRequest, organizationQuery } from "@/lib/api-client";
import type { ApiKeyCreate, ApiKeyCreated, ApiKeyPage, ApiKeyView } from "@/types/api";

export const apiKeysApi = {
  list: (org: string, page: number) => apiRequest<ApiKeyPage>(`/api-keys?${organizationQuery(org)}&page=${page}`),
  create: (org: string, body: ApiKeyCreate) => apiRequest<ApiKeyCreated>(`/api-keys?${organizationQuery(org)}`, { method: "POST", body: JSON.stringify(body) }),
  revoke: (org: string, id: string) => apiRequest<ApiKeyView>(`/api-keys/${id}/revoke?${organizationQuery(org)}`, { method: "POST" }),
};
