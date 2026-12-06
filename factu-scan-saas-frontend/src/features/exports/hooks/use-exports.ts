"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { exportsApi } from "../api/exports-api";
import type { ExportFilters, ExportFormat } from "../types";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

export function useExportPreview(org: string, filters: ExportFilters) {
  return useQuery({ queryKey: ["export-preview", org, filters], queryFn: () => exportsApi.preview(org, filters) });
}
export function useExportDownload(org: string, filters: ExportFilters) {
  const { handlePlanError } = usePlans();
  return useMutation({ mutationFn: (format: ExportFormat) => exportsApi.download(org, filters, format), onError: handlePlanError, onSuccess: (blob, format) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `factuscan-factures-validees.${format}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  } });
}
