"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Download, FileScan, FolderOpen, LayoutDashboard, ListChecks, Users } from "lucide-react";

export const navigationItems = [
  { href: "/dashboard", label: "Vue d’ensemble", Icon: LayoutDashboard },
  { href: "/invoices", label: "Factures", Icon: FileScan },
  { href: "/clients", label: "Dossiers clients", Icon: FolderOpen },
  { href: "/review", label: "À vérifier", Icon: ListChecks },
  { href: "/exports", label: "Exports", Icon: Download },
  { href: "/team", label: "Équipe", Icon: Users },
];

export function Navigation({ close, compact = false }: { close?: () => void; compact?: boolean }) {
  const pathname = usePathname();
  return <nav aria-label="Navigation principale" className={compact ? "grid gap-1.5" : "grid gap-2"}>
    {navigationItems.map(({ href, label, Icon }) => {
      const active = pathname === href || pathname.startsWith(`${href}/`);
      return <Link key={href} href={href} onClick={close} aria-current={active ? "page" : undefined}
        className={`nav-item soft-focus flex min-h-12 items-center gap-3 rounded-xl px-3 text-sm font-medium whitespace-nowrap ${active ? "text-[var(--brand-hover)]" : "text-[var(--muted-text)]"}`}>
        <Icon size={compact ? 16 : 18} aria-hidden="true" />{label}
      </Link>;
    })}
  </nav>;
}
