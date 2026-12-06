"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { invoicesApi } from "../api/invoices-api";
import type { InvoiceUpdateRequest, ReasonRequest } from "@/types/api";

export function useInvoiceLifecycle(org: string, id: string) {
  const cache = useQueryClient();
  function refresh() {
    for (const key of ["invoices", "invoice", "review", "review-history", "review-queue", "invoice-duplicates", "export-preview", "dashboard-statistics"])
      cache.invalidateQueries({ queryKey: [key, org] });
  }
  const update = useMutation({ mutationFn: (body: InvoiceUpdateRequest) => invoicesApi.update(org, id, body), onSuccess: invoice => {
    cache.setQueryData(["invoice", org, id], invoice);
    refresh();
    toast.success("Document mis à jour.");
  }, onError: refresh });
  const remove = useMutation({ mutationFn: (body: ReasonRequest) => invoicesApi.remove(org, id, body), onSuccess: () => {
    cache.removeQueries({ queryKey: ["invoice", org, id] });
    refresh();
    toast.success("Facture supprimée de votre espace.");
  }, onError: refresh });
  return { update, remove };
}
