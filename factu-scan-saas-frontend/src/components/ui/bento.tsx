import type { ComponentType, ReactNode } from "react";
import { SoftCard } from "./soft/soft-card";
import { Skeleton } from "./skeleton";
import { AnimatedNumber } from "./motion";

export function KpiCard({ label, value, Icon, hint, error, pending }: {
  label: string; value?: number; Icon: ComponentType<{ size?: number; "aria-hidden"?: boolean }>;
  hint: ReactNode; error?: string; pending?: boolean;
}) {
  return <SoftCard className="flex h-full flex-col">
    <div className="flex items-center justify-between gap-3"><h2 className="text-sm font-medium text-[var(--muted-text)]">{label}</h2><span className="icon-tile"><Icon size={20} aria-hidden /></span></div>
    {pending ? <div role="status" className="my-4"><span className="sr-only">Chargement de {label}</span><Skeleton className="h-10 w-24" /></div> : error ? <p role="alert" className="my-4 text-xs text-[var(--error)]">{error}</p> : <p className="font-heading my-3 text-4xl font-semibold tabular-nums">{value === undefined ? "—" : <AnimatedNumber value={value} options={{ maximumFractionDigits: 0 }} />}</p>}
    <div className="mt-auto text-xs text-[var(--muted-text)]">{hint}</div>
  </SoftCard>;
}

export function EmptyState({ Icon, title, children }: {
  Icon: ComponentType<{ size?: number; "aria-hidden"?: boolean }>; title: string; children: ReactNode;
}) {
  return <div className="flex flex-col items-center px-4 py-12 text-center"><span className="icon-tile mb-4"><Icon size={24} aria-hidden /></span><h2 className="font-heading text-base font-semibold">{title}</h2><div className="mt-2 max-w-sm text-sm leading-relaxed text-[var(--muted-text)]">{children}</div></div>;
}
