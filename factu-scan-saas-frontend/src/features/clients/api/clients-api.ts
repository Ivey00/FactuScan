import { apiRequest, organizationQuery } from "@/lib/api-client";
import type { ClientCreate, ClientView } from "@/types/api";

export const clientsApi = {
  list: (id: string) => apiRequest<ClientView[]>(`/clients?${organizationQuery(id)}`),
  create: (id: string, input: ClientCreate) => apiRequest<ClientView>(`/clients?${organizationQuery(id)}`, { method: "POST", body: JSON.stringify(input) }),
  rename: (organizationId: string, folderId: string, input: ClientCreate) => apiRequest<ClientView>(`/clients/${folderId}?${organizationQuery(organizationId)}`, { method: "PATCH", body: JSON.stringify(input) }),
  remove: (organizationId: string, folderId: string) => apiRequest<void>(`/clients/${folderId}?${organizationQuery(organizationId)}`, { method: "DELETE" }),
};
