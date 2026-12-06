"use client";

import { createContext, useContext, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { FileScan, LogOut, Menu, ChevronDown, ShieldCheck, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { useLogout, useSession } from "@/features/auth/hooks/use-auth";
import type { AuthSession, Organization } from "@/features/auth/types";
import { Navigation } from "./navigation";
import { PageBreadcrumbs } from "./page-breadcrumbs";
import { selectOrganization, useSelectedOrganization } from "@/lib/organization-selection";
import { InvitationNotification, ReceivedInvitations } from "@/features/team/components/received-invitations";
import { PlansButton, PlansProvider } from "@/features/subscriptions/components/plans-provider";
import { AppearanceButton } from "./appearance-button";
import { PageTransition } from "@/components/ui/motion";

const OrganizationContext = createContext<{ organization: Organization; user: AuthSession["user"] } | null>(null);

export function useOrganization() {
  const context = useContext(OrganizationContext);
  if (!context) throw new Error("Organization context is unavailable");
  return context;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const session = useSession();
  const logout = useLogout();
  const router = useRouter();
  const selected = useSelectedOrganization();
  const [menuOpen, setMenuOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  useEffect(() => {
    if (session.isSuccess && !session.data) router.replace("/login");
  }, [session.isSuccess, session.data, router]);
  if (session.isPending) return <p role="status" className="p-10">Chargement de votre espace…</p>;
  if (session.error) return <main className="p-10"><p role="alert" className="mb-5">{session.error.message}</p><SoftButton onClick={() => session.refetch()}>Réessayer</SoftButton></main>;
  if (!session.data) return <p role="status" className="p-10">Redirection vers la connexion…</p>;
  const { organizations, user } = session.data;
  const organization = organizations.find((item) => item.id === selected) ?? organizations[0];
  if (!organization) return <main className="mx-auto w-full max-w-2xl space-y-5 p-6"><h1 className="font-heading text-2xl font-bold">Rejoindre votre cabinet</h1><p>Votre compte est connecté. Acceptez une invitation pour accéder à un espace.</p><ReceivedInvitations /><SoftButton variant="secondary" onClick={() => logout.mutate()}>Se déconnecter</SoftButton>{logout.error && <p role="alert">{logout.error.message}</p>}</main>;
  return <OrganizationContext value={{ organization, user }}>
    <PlansProvider key={organization.id} organization={organization}>
    <div className={`workspace-shell min-h-dvh w-full ${collapsed ? "lg:pl-20" : "lg:pl-60"}`}>
      <a href="#main-content" className="soft-focus sr-only fixed top-3 left-3 z-50 rounded-xl bg-[var(--surface)] p-3 focus:not-sr-only">Aller au contenu</a>
      <aside id="workspace-sidebar" className={`workspace-sidebar fixed inset-y-0 left-0 z-40 hidden flex-col overflow-y-auto border-r border-border bg-card py-6 lg:flex ${collapsed ? "w-20 px-2" : "w-60 px-4"}`} aria-label="Espace FactuScan">
        <div className={`mb-6 flex gap-2 ${collapsed ? "flex-col items-center" : "items-center justify-between"}`}><Link href="/dashboard" aria-label="FactuScan, vue d’ensemble" className="soft-focus flex min-w-0 items-center gap-2 rounded-xl font-heading text-lg font-bold"><span className="icon-tile"><FileScan size={24} aria-hidden="true" /></span>{!collapsed && "FactuScan"}</Link><button type="button" onClick={() => setCollapsed(value => !value)} aria-controls="workspace-sidebar" aria-expanded={!collapsed} aria-label={collapsed ? "Développer la navigation" : "Réduire la navigation"} title={collapsed ? "Développer la navigation" : "Réduire la navigation"} className="soft-focus flex size-9 shrink-0 items-center justify-center rounded-lg text-[var(--muted-text)] hover:bg-muted">{collapsed ? <PanelLeftOpen size={17} /> : <PanelLeftClose size={17} />}</button></div>
        <p className={`mb-3 px-3 text-[10px] font-semibold tracking-[0.16em] text-[var(--muted-text)] ${collapsed ? "sr-only" : ""}`}>ESPACE DE TRAVAIL</p>
        <Navigation compact collapsed={collapsed} />
        <div className={`mt-auto space-y-4 pt-8 ${collapsed ? "hidden" : ""}`}>
          <div className="rounded-2xl border border-border bg-[var(--background)] p-4"><ShieldCheck size={20} className="mb-3 text-[var(--brand-hover)]" aria-hidden="true" /><p className="text-sm font-semibold">Votre cabinet, au clair.</p><p className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]">Vos documents et vos collaborateurs dans un seul espace.</p><PlansButton className="mt-4 w-full text-xs" /></div>
          <div className="flex min-w-0 items-center gap-3 border-t border-border px-2 pt-4"><span className="icon-tile text-sm font-bold" aria-hidden="true">{user.full_name.slice(0, 1).toUpperCase()}</span><div className="min-w-0"><p className="truncate text-sm font-semibold">{user.full_name}</p><p className="mt-1 truncate text-xs text-[var(--muted-text)]">{user.email}</p></div></div>
        </div>
      </aside>
      <header className="sticky top-0 z-30 border-b border-border bg-card" data-testid="top-navigation">
        <div className="mx-auto flex min-h-20 max-w-[1440px] items-center justify-between gap-3 px-4 py-3 sm:px-6 lg:px-8">
          <Link href="/dashboard" className="soft-focus flex shrink-0 items-center gap-2 rounded-lg font-heading text-lg font-bold lg:hidden"><FileScan size={24} className="text-[var(--brand-hover)]" aria-hidden="true" /><span className="hidden sm:inline">FactuScan</span></Link>
          <div className="min-w-0"><p className="truncate text-sm font-semibold">{organization.name}</p><p className="mt-1 text-xs text-[var(--muted-text)]"><span className="hidden sm:inline">Espace comptable · </span>Plan {organization.plan === "free" ? "Gratuit" : "Pro"}</p></div>
          <div className="ml-auto flex shrink-0 items-center gap-2">
            <InvitationNotification />
            <AppearanceButton />
            <DropdownMenu>
              <DropdownMenuTrigger aria-label="Menu du compte" className="soft-focus flex min-h-11 items-center gap-2 rounded-xl border border-border px-3 text-sm"><span className="hidden max-w-32 truncate font-medium sm:block">{user.full_name}</span><span className="sm:hidden" aria-hidden="true">{user.full_name.slice(0, 1).toUpperCase()}</span><ChevronDown size={16} aria-hidden="true" /></DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="min-w-56 rounded-xl p-2"><DropdownMenuGroup><DropdownMenuLabel>{user.email}</DropdownMenuLabel><DropdownMenuItem disabled={logout.isPending} onClick={() => logout.mutate()} className="min-h-11 rounded-lg"><LogOut size={16} aria-hidden="true" />{logout.isPending ? "Déconnexion…" : "Se déconnecter"}</DropdownMenuItem></DropdownMenuGroup></DropdownMenuContent>
            </DropdownMenu>
            <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
              <SheetTrigger className="soft-focus flex size-11 items-center justify-center rounded-xl border border-border lg:hidden" aria-label="Ouvrir le menu"><Menu /></SheetTrigger>
              <SheetContent side="left" className="bg-card p-6"><SheetHeader><SheetTitle>Navigation FactuScan</SheetTitle></SheetHeader><p className="my-5 text-sm font-medium">{organization.name} · Plan {organization.plan === "free" ? "Gratuit" : "Pro"}</p><Navigation close={() => setMenuOpen(false)} /><PlansButton className="mt-6 w-full" /></SheetContent>
            </Sheet>
          </div>
        </div>
        {organizations.length > 1 && <div className="mx-auto max-w-[1440px] px-4 pb-3 sm:px-6 lg:px-8"><label className="flex flex-wrap items-center gap-3 text-xs font-medium">Organisation active<select aria-label="Organisation active" value={organization.id} onChange={(event) => selectOrganization(event.target.value)} className="soft-input soft-focus min-h-11 max-w-full rounded-xl px-3 text-sm">
          {organizations.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label></div>}
      </header>
      <main id="main-content" tabIndex={-1} className="mx-auto min-w-0 max-w-[1440px] px-4 py-6 outline-none sm:px-6 lg:px-8 lg:py-8">
        <PageBreadcrumbs />
        {logout.error && <p role="alert" className="mb-5 text-[var(--error)]">{logout.error.message}</p>}
        <PageTransition key={organization.id}>{children}</PageTransition>
      </main>
    </div>
    </PlansProvider>
  </OrganizationContext>;
}
