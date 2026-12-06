"use client";

import Link from "next/link";
import { ArrowUpRight, CircleCheck, Clock3, FileScan, FileUp, FolderOpen, ShieldCheck, TriangleAlert } from "lucide-react";
import { useOrganization } from "@/components/layout/app-shell";
import { KpiCard } from "@/components/ui/bento";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { Skeleton } from "@/components/ui/skeleton";
import { useInvoices } from "@/features/invoices/hooks/use-invoices";
import { useClients } from "@/features/clients/hooks/use-clients";
import { InvoiceTable } from "@/features/invoices/components/invoice-table";
import { UsageCard } from "@/features/invoices/components/usage-card";

export function DashboardHome() {
  const { organization, user } = useOrganization();
  const filters = { page: 1, search: "", status: "", client: "" };
  const invoices = useInvoices(organization.id, filters);
  const validated = useInvoices(organization.id, { ...filters, status: "validated" });
  const pending = useInvoices(organization.id, { ...filters, status: "pending" });
  const failed = useInvoices(organization.id, { ...filters, status: "failed" });
  const clients = useClients(organization.id);
  const metrics = [
    { label: "Total des factures", Icon: FileScan, query: invoices, hint: "Tous les documents de votre organisation" },
    { label: "Factures validées", Icon: CircleCheck, query: validated, hint: "Vérifiées et prêtes pour l’export" },
    { label: "En attente de lecture", Icon: Clock3, query: pending, hint: "Documents en cours de traitement" },
    { label: "Échecs de traitement", Icon: TriangleAlert, query: failed, hint: "Documents nécessitant votre attention" },
  ];
  return <>
    <div className="mb-7 flex flex-wrap items-center justify-between gap-5">
      <div><p className="mb-2 text-[10px] font-semibold tracking-[0.18em] text-[var(--brand-hover)]">VOTRE ESPACE COMPTABLE</p><h1 className="font-heading text-2xl font-semibold sm:text-3xl">Bienvenue, {user.full_name}.</h1><p className="mt-2 text-sm text-[var(--muted-text)]">Une vue claire sur vos documents et votre activité.</p></div>
      <Link href="/invoices?tab=upload" className="soft-button soft-focus inline-flex min-h-11 items-center gap-2 rounded-xl bg-[var(--brand-button)] px-4 text-sm font-semibold text-white hover:bg-[var(--brand-pressed)]"><FileUp size={18} aria-hidden="true" />Déposer une facture</Link>
    </div>
    <div className="bento-grid">
      {metrics.map(({ label, Icon, query, hint }) => <div key={label} className="col-span-12 sm:col-span-6 xl:col-span-3"><KpiCard label={label} Icon={Icon} value={query.data?.total} pending={query.isPending} error={query.error?.message} hint={query.error ? <button onClick={() => query.refetch()} className="soft-focus rounded underline">Réessayer</button> : hint} /></div>)}
      <SoftCard className="col-span-12 flex flex-col lg:col-span-8">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2"><div><h2 className="font-heading text-base font-semibold">Derniers dépôts</h2><p className="mt-1 text-xs text-[var(--muted-text)]">Retrouvez et vérifiez vos documents récents.</p></div><Link href="/invoices" className="soft-focus inline-flex min-h-11 items-center gap-1 rounded-lg px-2 text-xs font-semibold text-[var(--brand-hover)]">Tout voir<ArrowUpRight size={16} aria-hidden="true" /></Link></div>
        {invoices.isPending && <div role="status" className="space-y-4 py-5"><span className="sr-only">Chargement des derniers dépôts</span>{[0, 1, 2].map(i => <Skeleton key={i} className="h-14 w-full" />)}</div>}
        {invoices.error && <div className="py-8"><p role="alert" className="mb-4 text-sm text-[var(--error)]">{invoices.error.message}</p><SoftButton variant="secondary" onClick={() => invoices.refetch()}>Réessayer</SoftButton></div>}
        {invoices.data && <InvoiceTable invoices={invoices.data.items.slice(0, 5)} />}
      </SoftCard>
      <div className="col-span-12 grid content-start gap-5 lg:col-span-4">
        <UsageCard organizationId={organization.id} />
        <SoftCard><div className="flex items-center gap-3"><span className="icon-tile"><FolderOpen size={20} aria-hidden="true" /></span><h2 className="font-heading text-base font-semibold">Dossiers clients</h2></div>{clients.isPending && <p role="status" className="mt-4 text-sm">Chargement…</p>}{clients.error && <p role="alert" className="mt-4 text-sm text-[var(--error)]">{clients.error.message}</p>}{clients.data && <p className="mt-4 text-sm text-[var(--muted-text)]"><strong className="mr-2 text-3xl font-semibold text-[var(--text)]">{clients.data.length}</strong>dossier(s) dans votre espace</p>}<Link href="/clients" className="soft-focus mt-4 inline-flex min-h-11 items-center gap-2 rounded-lg text-xs font-semibold text-[var(--brand-hover)]">Ouvrir les dossiers<ArrowUpRight size={16} aria-hidden="true" /></Link></SoftCard>
      </div>
      <SoftCard className="col-span-12 flex flex-wrap items-center justify-between gap-5 bg-[var(--brand-light)]"><div className="flex items-start gap-4"><span className="icon-tile"><ShieldCheck size={24} aria-hidden="true" /></span><div><h2 className="font-heading text-base font-semibold">La dernière vérification vous appartient.</h2><p className="mt-2 max-w-xl text-sm leading-relaxed text-[var(--muted-text)]">L’OCR prépare la saisie. Comparez les champs extraits à l’original avant de valider vos factures.</p></div></div><Link href="/review" className="soft-focus inline-flex min-h-11 items-center gap-2 rounded-xl border border-border bg-card px-4 text-sm font-semibold">Vérifier les factures<ArrowUpRight size={16} aria-hidden="true" /></Link></SoftCard>
    </div>
  </>;
}
