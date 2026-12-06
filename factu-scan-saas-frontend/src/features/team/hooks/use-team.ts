"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { sessionKey } from "@/features/auth/hooks/use-auth";
import { teamApi } from "../api/team-api";
import type { EmailDeliveryView, InvitationCreate, MemberRoleRequest } from "@/types/api";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

type TeamCommand = { invite: InvitationCreate } | { id: string; role: MemberRoleRequest["role"] } | { remove: string } | { id: string; action: "resend" | "revoke" };

export function useTeam(org: string) {
  return useQuery({ queryKey: ["team", org], queryFn: () => teamApi.members(org) });
}

export function useInvitations(org: string, page: number, enabled: boolean) {
  return useQuery({ queryKey: ["invitations", org, page], queryFn: () => teamApi.invitations(org, page), enabled });
}

export function useInvitationDelivery(org: string) {
  return useQuery({ queryKey: ["invitation-delivery", org], queryFn: () => teamApi.delivery(org), staleTime: 0 });
}

export function useTeamCommand(org: string) {
  const cache = useQueryClient();
  const { handlePlanError } = usePlans();
  return useMutation({ mutationFn: async (command: TeamCommand) => {
    if ("invite" in command) return teamApi.invite(org, command.invite);
    if ("remove" in command) return teamApi.remove(org, command.remove);
    if ("role" in command) return teamApi.role(org, command.id, { role: command.role });
    return teamApi.invitationAction(org, command.id, command.action);
  }, onError: handlePlanError, onSuccess: (_, command) => {
    cache.invalidateQueries({ queryKey: ["team", org] });
    cache.invalidateQueries({ queryKey: ["invitations", org] });
    cache.invalidateQueries({ queryKey: sessionKey });
    const sent = "invite" in command || ("action" in command && command.action === "resend");
    const local = cache.getQueryData<EmailDeliveryView>(["invitation-delivery", org])?.mode === "local";
    toast.success(sent ? local ? "Invitation déposée dans la boîte de test locale." : "Invitation transmise au serveur e-mail." : "Équipe mise à jour.");
  }});
}
