"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ApiError } from "@/lib/api-client";
import { reviewsApi } from "../api/reviews-api";
import type { CorrectionRequest, ReviewAction, ReviewView } from "../types";

export function useReview(org: string, id: string) {
  return useQuery({ queryKey: ["review", org, id], queryFn: () => reviewsApi.view(org, id), refetchOnWindowFocus: false });
}

export function useReviewHistory(org: string, id: string, page: number) {
  return useQuery({ queryKey: ["review-history", org, id, page], queryFn: () => reviewsApi.history(org, id, page) });
}

export function useReviewDuplicates(org: string, id: string, revision: number, page: number) {
  return useQuery({ queryKey: ["invoice-duplicates", org, id, revision, page], queryFn: () => reviewsApi.duplicates(org, id, page) });
}

export function useReviewQueue(org: string, page: number, client: string) {
  return useQuery({ queryKey: ["review-queue", org, page, client], queryFn: () => reviewsApi.queue(org, page, client), refetchInterval: 5000 });
}

type Command = { save: CorrectionRequest } | { action: ReviewAction; revision: number; reason?: string };
export function useReviewCommand(org: string, id: string) {
  const cache = useQueryClient();
  function invalidate() {
    for (const key of ["invoice", "invoices", "invoice-duplicates", "review-history", "review-queue", "export-preview", "dashboard-statistics"])
      cache.invalidateQueries({ queryKey: [key, org] });
  }
  return useMutation({ mutationFn: (command: Command) => "save" in command ? reviewsApi.save(org, id, command.save) : reviewsApi.action(org, id, command.action, command.revision, command.reason),
    onSuccess: (view: ReviewView, command) => {
      cache.setQueryData(["review", org, id], view);
      invalidate();
      toast.success("save" in command ? "Corrections et confirmations enregistrées." : command.action === "validate" ? "Facture validée." : "État de la facture mis à jour.");
    },
    onError: (error) => {
      invalidate();
      if (error instanceof ApiError && error.code === "validation_blocked") cache.invalidateQueries({ queryKey: ["review", org, id] });
    },
  });
}
