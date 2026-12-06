"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useClients } from "@/features/clients/hooks/use-clients";
import { useInvoices } from "../hooks/use-invoices";
import { invoiceStatuses } from "../copy";
import { InvoiceTable } from "./invoice-table";
import { InvoiceUpload } from "./invoice-upload";
import { UsageCard } from "./usage-card";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import { Skeleton } from "@/components/ui/skeleton";

export function InvoicesWorkspace() {
  const { organization } = useOrganization();
  const params = useSearchParams();
  const [tab, setTab] = useState(params.get("tab") === "upload" ? "upload" : "list");
  const [filters, setFilters] = useState({ page: 1, search: "", status: Object.hasOwn(invoiceStatuses, params.get("status") ?? "") ? params.get("status")! : "", client: params.get("client") ?? "" });
  const invoices = useInvoices(organization.id, filters);
  const clients = useClients(organization.id);
  const update = (value: Partial<typeof filters>) => setFilters({ ...filters, ...value, page: 1 });
  return <>
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4"><div><h1 className="font-heading text-3xl font-semibold">Vos factures</h1><p className="mt-2 text-sm text-[var(--muted-text)]">Du dépôt à la lecture, suivez chaque document de votre cabinet.</p></div><SoftButton onClick={() => setTab("upload")}>Déposer une facture</SoftButton></div>
    <SoftTabs value={tab} onValueChange={value => setTab(String(value))} className="min-w-0 gap-4">
      <SoftTabsList aria-label="Espace factures"><SoftTabsTrigger value="list">Mes factures</SoftTabsTrigger><SoftTabsTrigger value="upload">Déposer</SoftTabsTrigger><SoftTabsTrigger value="usage">Utilisation</SoftTabsTrigger></SoftTabsList>
      <SoftTabsContent value="list">
      <SoftCard className="min-w-0 self-start">
        <div className="mb-4 grid gap-4 rounded-xl bg-[var(--background)] p-4 sm:grid-cols-3">
          <div><label htmlFor="invoice-search" className="mb-2 block text-xs font-medium">Rechercher un document</label><SoftInput id="invoice-search" value={filters.search} maxLength={100} onChange={(event) => update({ search: event.target.value })} placeholder="Nom du fichier" /></div>
          <div><label htmlFor="invoice-status" className="mb-2 block text-xs font-medium">État</label><select id="invoice-status" value={filters.status} onChange={(event) => update({ status: event.target.value })} className="soft-focus soft-input min-h-12 w-full rounded-2xl bg-[var(--surface)] px-3 text-sm"><option value="">Tous les états</option>{Object.entries(invoiceStatuses).map(([key, value]) => <option key={key} value={key}>{value.label}</option>)}</select></div>
          <div><label htmlFor="invoice-client" className="mb-2 block text-xs font-medium">Dossier client</label><select id="invoice-client" value={filters.client} onChange={(event) => update({ client: event.target.value })} className="soft-focus soft-input min-h-12 w-full rounded-2xl bg-[var(--surface)] px-3 text-sm"><option value="">Tous les dossiers</option>{clients.data?.map((client) => <option key={client.id} value={client.id}>{client.name}</option>)}</select></div>
        </div>
        {invoices.isPending && <div role="status" className="space-y-3 py-5"><span className="sr-only">Chargement des factures…</span>{[0, 1, 2, 3].map(row => <Skeleton key={row} className="h-16 w-full" />)}</div>}
        {invoices.error && <div className="py-8"><p role="alert" className="mb-4 text-sm text-[var(--error)]">{invoices.error.message}</p><SoftButton onClick={() => invoices.refetch()}>Réessayer</SoftButton></div>}
        {invoices.data && <><InvoiceTable invoices={invoices.data.items} /><div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--text)]/10 pt-5 text-xs"><span>{invoices.data.total} document(s)</span><div className="flex items-center gap-3"><SoftButton variant="secondary" className="text-xs" disabled={filters.page <= 1} onClick={() => setFilters({ ...filters, page: filters.page - 1 })}>Précédent</SoftButton><span>Page {filters.page}</span><SoftButton variant="secondary" className="text-xs" disabled={filters.page * invoices.data.page_size >= invoices.data.total} onClick={() => setFilters({ ...filters, page: filters.page + 1 })}>Suivant</SoftButton></div></div></>}
      </SoftCard>
      </SoftTabsContent>
      <SoftTabsContent value="upload" keepMounted><div className="max-w-2xl"><InvoiceUpload onUploaded={() => setTab("list")} /></div></SoftTabsContent>
      <SoftTabsContent value="usage"><div className="max-w-2xl"><UsageCard organizationId={organization.id} /></div></SoftTabsContent>
    </SoftTabs>
  </>;
}
