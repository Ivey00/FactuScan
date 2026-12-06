"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiKeysApi } from "../api/api-keys-api";
import type { ApiKeyCreate } from "@/types/api";

export function useApiKeys(org: string, page: number) {
  return useQuery({ queryKey: ["api-keys", org, page], queryFn: () => apiKeysApi.list(org, page) });
}

export function useCreateApiKey(org: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: (body: ApiKeyCreate) => apiKeysApi.create(org, body), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["api-keys", org] });
    toast.success("Clé créée. Enregistrez-la maintenant.");
  }});
}

export function useRevokeApiKey(org: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: (id: string) => apiKeysApi.revoke(org, id), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["api-keys", org] });
    toast.success("Clé API révoquée.");
  }});
}
