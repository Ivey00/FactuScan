"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { invoicesApi } from "../api/invoices-api";
import type { InvoiceFilters } from "../types";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

export function useInvoices(organizationId: string, filters: InvoiceFilters) {
  return useQuery({ queryKey: ["invoices", organizationId, filters], queryFn: () => invoicesApi.list(organizationId, filters), refetchInterval: 3000 });
}

export function useInvoice(organizationId: string, id: string) {
  return useQuery({ queryKey: ["invoice", organizationId, id], queryFn: () => invoicesApi.detail(organizationId, id),
    refetchInterval: (query) => query.state.data?.status === "pending" ? 2000 : false });
}

export function useUsage(organizationId: string) {
  return useQuery({ queryKey: ["usage", organizationId], queryFn: () => invoicesApi.usage(organizationId) });
}

export function useUploadInvoice(organizationId: string) {
  const cache = useQueryClient();
  const { handlePlanError } = usePlans();
  return useMutation({ mutationFn: ({ clientId, file, onProgress }: { clientId: string; file: File; onProgress?: (percent: number) => void }) => invoicesApi.upload(organizationId, clientId, file, onProgress), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["invoices", organizationId] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    cache.invalidateQueries({ queryKey: ["usage", organizationId] });
    toast.success("Facture déposée. Le traitement OCR est en attente.");
  }, onError: handlePlanError });
}

export function useRetryInvoice(organizationId: string, id: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: () => invoicesApi.retry(organizationId, id), onSuccess: () => {
    cache.invalidateQueries({ queryKey: ["invoice", organizationId, id] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    toast.success("Traitement relancé, sans décompte de pages supplémentaire.");
  }});
}

export function useReprocessInvoice(organizationId: string, id: string) {
  const cache = useQueryClient();
  return useMutation({ mutationFn: () => invoicesApi.reprocess(organizationId, id), onSuccess: (invoice) => {
    cache.setQueryData(["invoice", organizationId, id], invoice);
    cache.invalidateQueries({ queryKey: ["review", organizationId, id] });
    cache.invalidateQueries({ queryKey: ["review-history", organizationId, id] });
    cache.invalidateQueries({ queryKey: ["review-queue", organizationId] });
    cache.invalidateQueries({ queryKey: ["invoices", organizationId] });
    cache.invalidateQueries({ queryKey: ["dashboard-statistics", organizationId] });
    toast.success("Nouvelle lecture programmée, sans décompte de pages supplémentaire.");
  }});
}
