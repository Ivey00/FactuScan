"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Download, FileScan, FolderOpen, LayoutDashboard, ListChecks, Users } from "lucide-react";
import { LayoutGroup, motion, useReducedMotion } from "motion/react";
import { useId } from "react";
import { motionEase, motionTiming } from "@/lib/motion";

export const navigationItems = [
  { href: "/dashboard", label: "Vue d’ensemble", Icon: LayoutDashboard },
  { href: "/invoices", label: "Factures", Icon: FileScan },
  { href: "/clients", label: "Dossiers clients", Icon: FolderOpen },
  { href: "/review", label: "À vérifier", Icon: ListChecks },
  { href: "/exports", label: "Exports", Icon: Download },
  { href: "/team", label: "Équipe", Icon: Users },
];

export function Navigation({ close, compact = false, collapsed = false }: { close?: () => void; compact?: boolean; collapsed?: boolean }) {
  const pathname = usePathname();
  const id = useId();
  const reduce = useReducedMotion();
  return <LayoutGroup id={id}><nav aria-label="Navigation principale" className={compact ? "grid gap-1.5" : "grid gap-2"}>
    {navigationItems.map(({ href, label, Icon }) => {
      const active = pathname === href || pathname.startsWith(`${href}/`);
      return <Link key={href} href={href} onClick={close} aria-current={active ? "page" : undefined} aria-label={collapsed ? label : undefined} title={collapsed ? label : undefined}
        className={`nav-item soft-focus flex min-h-12 items-center gap-3 rounded-xl px-3 text-sm font-medium whitespace-nowrap ${collapsed ? "justify-center" : ""} ${active ? "text-[var(--brand-hover)]" : "text-[var(--muted-text)]"}`}>
        {active && <motion.span aria-hidden="true" layoutId="active-navigation" className="nav-active" transition={{ duration: reduce ? 0 : motionTiming.component, ease: motionEase }} />}
        <Icon size={compact ? 16 : 18} aria-hidden="true" /><span className={collapsed ? "sr-only" : ""}>{label}</span>
      </Link>;
    })}
  </nav></LayoutGroup>;
}
