"use client";

import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useReducedMotion } from "motion/react";
import type { DashboardStatistics } from "@/types/api";
import { invoiceStatuses } from "@/features/invoices/copy";
import { motionTiming } from "@/lib/motion";

const statusColors: Record<string, string> = {
  pending: "var(--muted-text)", read: "var(--info)", requires_validation: "var(--warning)",
  validated: "var(--success)", failed: "var(--error)", rejected: "var(--chart-5)",
};
const month = (key: string) => new Intl.DateTimeFormat("fr-FR", { month: "short", year: "2-digit", timeZone: "UTC" }).format(new Date(`${key}-01T00:00:00Z`));
const tooltipStyle = { borderRadius: 12, border: "1px solid var(--border)", background: "var(--popover)", color: "var(--text)", boxShadow: "var(--shadow-popover)" };

export function ActivityChart({ data }: { data: DashboardStatistics["monthly"] }) {
  const reduce = useReducedMotion();
  return <div className="h-64 min-w-0" role="img" aria-label="Nombre de factures déposées et validées par mois. Les mêmes données sont disponibles dans le tableau ci-dessous.">
    <ResponsiveContainer width="100%" height="100%" minWidth={0}>
      <BarChart data={data} accessibilityLayer margin={{ top: 16, right: 0, left: -24, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="3 5" />
        <XAxis dataKey="month" tickFormatter={month} axisLine={false} tickLine={false} tick={{ fill: "var(--muted-text)", fontSize: 11 }} minTickGap={22} />
        <YAxis allowDecimals={false} domain={[0, "auto"]} axisLine={false} tickLine={false} tick={{ fill: "var(--muted-text)", fontSize: 11 }} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "var(--brand-light)" }} labelFormatter={value => month(String(value))} />
        <Bar dataKey="invoices" name="Factures déposées" fill="var(--brand)" radius={[5, 5, 0, 0]} maxBarSize={26} animationDuration={motionTiming.chart * 1000} isAnimationActive={!reduce} />
        <Bar dataKey="validated" name="Dont validées" fill="var(--success)" radius={[5, 5, 0, 0]} maxBarSize={26} animationDuration={motionTiming.chart * 1000} isAnimationActive={!reduce} />
      </BarChart>
    </ResponsiveContainer>
  </div>;
}

export function StatusChart({ counts }: { counts: DashboardStatistics["status_counts"] }) {
  const reduce = useReducedMotion();
  const data = Object.entries(counts).filter(([, value]) => value > 0).map(([status, value]) => ({ status, value, name: invoiceStatuses[status as keyof typeof invoiceStatuses]?.label ?? status }));
  return <div className="h-48 min-w-0" role="img" aria-label="Répartition des factures par état. Les effectifs figurent dans la légende.">
    <ResponsiveContainer width="100%" height="100%" minWidth={0}>
      <PieChart accessibilityLayer><Pie data={data} dataKey="value" nameKey="name" innerRadius="62%" outerRadius="90%" paddingAngle={data.length > 1 ? 3 : 0} stroke="var(--surface)" animationDuration={motionTiming.chart * 1000} isAnimationActive={!reduce}>
        {data.map(item => <Cell key={item.status} fill={statusColors[item.status]} />)}
      </Pie><Tooltip contentStyle={tooltipStyle} /></PieChart>
    </ResponsiveContainer>
  </div>;
}
