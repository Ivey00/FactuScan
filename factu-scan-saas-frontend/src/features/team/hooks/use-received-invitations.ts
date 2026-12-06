"use client";

import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { sessionKey, useSession } from "@/features/auth/hooks/use-auth";
import { selectOrganization } from "@/lib/organization-selection";
import type { ReceivedInvitation } from "@/types/api";
import { teamApi } from "../api/team-api";

export function useReceivedInvitations(page = 1) {
  const session = useSession();
  return useQuery({ queryKey: ["received-invitations", session.data?.user.id, page], queryFn: () => teamApi.received(page),
    enabled: !!session.data?.user.id, staleTime: 0, refetchInterval: 15000, refetchOnWindowFocus: "always" });
}

export function useAcceptReceivedInvitation() {
  const cache = useQueryClient();
  const router = useRouter();
  return useMutation({ mutationFn: ({ invitation, link }: { invitation: ReceivedInvitation; link: string }) => teamApi.acceptReceived(invitation.id, link), onSuccess: (session, { invitation }) => {
    cache.clear();
    cache.setQueryData(sessionKey, session);
    selectOrganization(invitation.organization_id);
    toast.success("Vous avez rejoint l’organisation.");
    router.replace("/team");
  }, onError: () => cache.invalidateQueries({ queryKey: ["received-invitations"] }) });
}
