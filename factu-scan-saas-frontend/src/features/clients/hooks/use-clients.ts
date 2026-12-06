"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { clientsApi } from "../api/clients-api";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

export function useClients(organizationId: string) {
  return useQuery({ queryKey: ["clients", organizationId], queryFn: () => clientsApi.list(organizationId) });
}

export function useCreateClient(organizationId: string) {
  const cache = useQueryClient();
  const { handlePlanError } = usePlans();
  return useMutation({ mutationFn: (name: string) => clientsApi.create(organizationId, { name }), onError: handlePlanError, onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["clients", organizationId] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    toast.success("Dossier client créé.");
  }});
}

export function useRenameClient(organizationId: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: ({ id, name }: { id: string; name: string }) => clientsApi.rename(organizationId, id, { name }), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["clients", organizationId] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    toast.success("Dossier client renommé.");
  }});
}

export function useDeleteClient(organizationId: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: (id: string) => clientsApi.remove(organizationId, id), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["clients", organizationId] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    toast.success("Dossier client supprimé.");
  }});
}
