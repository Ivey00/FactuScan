"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { ApiError } from "@/lib/api-client";
import { authApi } from "../api/auth-api";
import type { AuthSession, LoginInput, RegisterInput } from "../types";

export const sessionKey = ["auth", "session"];

export function useSession() {
  return useQuery({ queryKey: sessionKey, queryFn: async () => {
    try { return await authApi.me(); }
    catch (error) {
      if (error instanceof ApiError && error.status === 401) return null;
      throw error;
    }
  }});
}

export function useAuthenticate(mode: "login" | "register") {
  const cache = useQueryClient();
  const router = useRouter();
  return useMutation({
    mutationFn: (input: LoginInput | RegisterInput) => mode === "register"
      ? authApi.register(input as RegisterInput) : authApi.login(input),
    onSuccess: (session: AuthSession) => {
      cache.clear();
      cache.setQueryData(sessionKey, session);
      toast.success(mode === "register" ? "Votre espace est créé." : "Connexion réussie.");
      router.replace("/dashboard");
    },
  });
}

export function useLogout() {
  const cache = useQueryClient();
  const router = useRouter();
  return useMutation({ mutationFn: authApi.logout, onSuccess: () => {
    cache.clear();
    cache.setQueryData(sessionKey, null);
    router.replace("/login");
  }});
}
