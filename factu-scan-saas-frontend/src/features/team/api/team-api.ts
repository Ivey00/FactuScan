import { apiRequest, ApiError } from "@/lib/api-client";
import { authApi } from "@/features/auth/api/auth-api";
import type { AuthView, EmailDeliveryView, ReceivedInvitationPage, InvitationCreate, InvitationPage, InvitationPreview, InvitationRegister, InvitationView, MemberRoleRequest, TeamView } from "@/types/api";

const base = (org: string) => `/organizations/${org}`;
export const teamApi = {
  delivery: (org: string) => apiRequest<EmailDeliveryView>(base(org) + "/invitations/delivery"),
  received: (page: number) => apiRequest<ReceivedInvitationPage>(`/invitations/received?page=${page}`),
  acceptReceived: (id: string, link: string) => {
    let token: string | null = null;
    try { token = new URLSearchParams(new URL(link.trim()).hash.slice(1)).get("token"); } catch { /* Report a readable invalid-link error below. */ }
    if (!token) return Promise.reject(new ApiError(422, "invitation_link", "Collez le lien complet reçu dans votre e-mail d’invitation."));
    return apiRequest<AuthView>(`/invitations/received/${id}/accept`, { method: "POST", body: JSON.stringify({ token }) });
  },
  members: (org: string) => apiRequest<TeamView>(base(org) + "/members"),
  role: (org: string, id: string, body: MemberRoleRequest) => apiRequest<TeamView>(base(org) + `/members/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  remove: (org: string, id: string) => apiRequest<TeamView>(base(org) + `/members/${id}`, { method: "DELETE" }),
  invitations: (org: string, page: number) => apiRequest<InvitationPage>(base(org) + `/invitations?page=${page}`),
  invite: (org: string, body: InvitationCreate) => apiRequest<InvitationView>(base(org) + "/invitations", { method: "POST", body: JSON.stringify(body) }),
  invitationAction: (org: string, id: string, action: "resend" | "revoke") => apiRequest<InvitationView>(base(org) + `/invitations/${id}/${action}`, { method: "POST" }),
  preview: (token: string) => apiRequest<InvitationPreview>("/invitations/preview", { method: "POST", body: JSON.stringify({ token }) }),
  accept: (token: string) => apiRequest<AuthView>("/invitations/accept", { method: "POST", body: JSON.stringify({ token }) }),
  register: (body: InvitationRegister) => apiRequest<AuthView>("/invitations/register", { method: "POST", body: JSON.stringify(body) }),
  loginAndAccept: async (token: string, email: string, password: string) => {
    await authApi.login({ email, password });
    return teamApi.accept(token);
  },
};
