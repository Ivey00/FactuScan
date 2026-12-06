"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ChevronRight, Home } from "lucide-react";
import { navigationItems } from "./navigation";

export function PageBreadcrumbs() {
  const pathname = usePathname();
  const page = pathname === "/received-invites" ? { href: "/received-invites", label: "Invitations reçues" } : navigationItems.find(item => pathname === item.href || pathname.startsWith(item.href + "/"));
  const detail = pathname.startsWith("/invoices/");
  return <nav aria-label="Fil d’Ariane" className="mb-5 text-xs text-[var(--muted-text)]">
    <ol className="flex min-w-0 flex-wrap items-center gap-2">
      <li><Link href="/dashboard" aria-current={pathname === "/dashboard" ? "page" : undefined} className="soft-focus inline-flex min-h-11 items-center gap-2 rounded-lg py-1"><Home size={15} aria-hidden="true" />Accueil</Link></li>
      {page && page.href !== "/dashboard" && <><li aria-hidden="true"><ChevronRight size={14} /></li><li>{detail ? <Link href={page.href} className="soft-focus inline-flex min-h-11 items-center rounded-lg py-1">{page.label}</Link> : <span aria-current="page" className="font-medium text-[var(--text)]">{page.label}</span>}</li></>}
      {detail && <><li aria-hidden="true"><ChevronRight size={14} /></li><li><span aria-current="page" className="font-medium text-[var(--text)]">Détail de la facture</span></li></>}
    </ol>
  </nav>;
}
