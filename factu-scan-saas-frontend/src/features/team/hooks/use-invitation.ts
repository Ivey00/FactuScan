"use client";

import { useSyncExternalStore } from "react";
import { useRouter } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { authApi } from "@/features/auth/api/auth-api";
import { sessionKey } from "@/features/auth/hooks/use-auth";
import { selectOrganization } from "@/lib/organization-selection";
import { teamApi } from "../api/team-api";

const subscribe = (listener: () => void) => { window.addEventListener("hashchange", listener); return () => window.removeEventListener("hashchange", listener); };
const snapshot = () => new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "";

export function useInvitation() {
  const token = useSyncExternalStore(subscribe, snapshot, () => "");
  const preview = useQuery({ queryKey: ["invitation-preview", token], queryFn: () => teamApi.preview(token), enabled: !!token, retry: false });
  return { token, preview };
}

type JoinCommand = { mode: "accept" } | { mode: "login"; email: string; password: string } | { mode: "register"; full_name: string; password: string };

export function useJoinInvitation(token: string, organizationId: string) {
  const cache = useQueryClient();
  const router = useRouter();
  return useMutation({ mutationFn: (command: JoinCommand) => {
    if (command.mode === "register") return teamApi.register({ token, full_name: command.full_name, password: command.password });
    if (command.mode === "login") return teamApi.loginAndAccept(token, command.email, command.password);
    return teamApi.accept(token);
  }, onSuccess: session => {
    cache.clear();
    cache.setQueryData(sessionKey, session);
    selectOrganization(organizationId);
    toast.success("Vous avez rejoint l’organisation.");
    router.replace("/team");
  }, onError: () => cache.invalidateQueries({ queryKey: sessionKey }) });
}

export function useSwitchInviteAccount() {
  const cache = useQueryClient();
  return useMutation({ mutationFn: authApi.logout, onSuccess: () => {
    cache.clear();
    cache.setQueryData(sessionKey, null);
  }});
}
