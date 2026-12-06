"use client";

import { Layers3 } from "lucide-react";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { useUsage } from "../hooks/use-invoices";
import { AnimatedNumber, AnimatedProgress } from "@/components/ui/motion";

export function UsageCard({ organizationId }: { organizationId: string }) {
  const usage = useUsage(organizationId);
  return <SoftCard>
    <div className="flex items-center justify-between gap-3"><h2 className="font-heading text-base font-semibold">Pages ce mois-ci</h2><span className="icon-tile"><Layers3 size={20} aria-hidden="true" /></span></div>
    {usage.isPending && <p role="status" className="mt-4 text-sm">Chargement…</p>}
    {usage.error && <p role="alert" className="mt-4 text-sm">{usage.error.message}</p>}
    {usage.data && <><p className="mt-4 text-3xl font-bold tabular-nums"><AnimatedNumber value={usage.data.pages} options={{ maximumFractionDigits: 0 }} /><span className="text-base font-normal text-[var(--muted-text)]"> / {usage.data.limit}</span></p>
      <AnimatedProgress label="Pages utilisées ce mois-ci" value={usage.data.pages} max={usage.data.limit} />
      <p className="mt-3 text-xs text-[var(--muted-text)]">{Math.max(0, usage.data.limit - usage.data.pages)} page(s) restante(s) · Période {usage.data.month}</p><p className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]">Les relances OCR ne sont pas décomptées.</p></>}
  </SoftCard>;
}
