"use client";

import { useState } from "react";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import { ReviewPanel } from "@/features/reviews/components/review-panel";
import { ReviewHistory } from "@/features/reviews/components/review-history";
import { useInvoice, useReprocessInvoice, useRetryInvoice } from "../hooks/use-invoices";
import { useWideLayout } from "../hooks/use-wide-layout";
import { ExtractionFields } from "./extraction-fields";
import { InvoiceActions } from "./invoice-actions";
import { InvoicePreview } from "./invoice-preview";
import { StatusPill } from "./status-pill";

export function InvoiceDetail({ id }: { id: string }) {
  const { organization } = useOrganization();
  const result = useInvoice(organization.id, id);
  const retry = useRetryInvoice(organization.id, id);
  const reprocess = useReprocessInvoice(organization.id, id);
  const [tab, setTab] = useState("verification");
  const [dirty, setDirty] = useState(false);
  const wide = useWideLayout();
  if (result.isPending) return <p role="status">Chargement de la facture…</p>;
  if (result.error) return <SoftCard><p role="alert" className="mb-4">{result.error.message}</p><SoftButton onClick={() => result.refetch()}>Réessayer</SoftButton></SoftCard>;
  const invoice = result.data;
  const available = !!invoice.extraction && !["pending", "failed"].includes(invoice.status);
  return <>
    <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0 max-w-full"><h1 className="font-heading line-clamp-2 text-2xl font-bold break-all sm:text-3xl">{invoice.original_filename}</h1><div className="mt-3 flex flex-wrap items-center gap-4"><StatusPill status={invoice.status} /><span className="text-xs text-[var(--muted-text)]">{invoice.page_count} page(s) · {invoice.attempts} tentative(s)</span></div></div>
      <InvoiceActions org={organization.id} invoice={invoice} dirty={dirty} onEditFields={() => setTab("verification")} />
    </div>
    {invoice.status === "pending" && <SoftCard className="mb-5"><p role="status" className="text-sm">{invoice.processing ? "Lecture OCR en cours…" : "Document enregistré, en attente du worker OCR."}</p></SoftCard>}
    {invoice.processing_error && <SoftCard className="mb-5"><p role="alert" className="text-sm text-[var(--error)]">{invoice.processing_error}</p>{invoice.status === "failed" && <SoftButton className="mt-3" onClick={() => retry.mutate()} disabled={retry.isPending}>Relancer le traitement</SoftButton>}{retry.error && <p role="alert">{retry.error.message}</p>}</SoftCard>}
    <SoftTabs value={tab} onValueChange={value => setTab(String(value))} className="min-w-0 gap-4">
      <SoftTabsList aria-label="Sections de la facture">
        <SoftTabsTrigger value="verification">Vérification</SoftTabsTrigger>
        <SoftTabsTrigger value="document">Document</SoftTabsTrigger>
        <SoftTabsTrigger value="fields" disabled={!available}>Champs extraits</SoftTabsTrigger>
        <SoftTabsTrigger value="history">Historique</SoftTabsTrigger>
        <SoftTabsTrigger value="text" disabled={!available}>Texte OCR</SoftTabsTrigger>
      </SoftTabsList>
      <SoftTabsContent value="verification" keepMounted>
        {available && invoice.extraction ? <div className="grid min-w-0 items-start gap-6 lg:grid-cols-2">
          {wide && <div className="min-w-0 lg:sticky lg:top-28"><InvoicePreview invoice={invoice} org={organization.id} /></div>}
          <div className="min-w-0">{!wide && <SoftButton className="mb-4 text-sm" variant="secondary" onClick={() => setTab("document")}>Voir le document original</SoftButton>}<ReviewPanel key={id + "-" + invoice.extraction.version} org={organization.id} id={id} sources={invoice.extraction.fields} onDirtyChange={setDirty} /></div>
        </div> : <SoftCard><p className="text-sm">La vérification sera disponible après la lecture du document. L’original reste accessible dans l’onglet Document.</p></SoftCard>}
      </SoftTabsContent>
      <SoftTabsContent value="document"><div className="max-w-4xl"><InvoicePreview invoice={invoice} org={organization.id} /></div></SoftTabsContent>
      <SoftTabsContent value="fields">{invoice.extraction && <ExtractionFields fields={invoice.extraction.fields} />}</SoftTabsContent>
      <SoftTabsContent value="history"><ReviewHistory org={organization.id} id={id} /></SoftTabsContent>
      <SoftTabsContent value="text">{invoice.extraction && <SoftCard><h2 className="font-heading mb-4 text-lg font-bold">Texte source (PDF / OCR)</h2><pre className="max-h-[60vh] overflow-auto text-xs leading-relaxed whitespace-pre-wrap">{invoice.extraction.raw_text || "Aucun texte détecté."}</pre></SoftCard>}</SoftTabsContent>
    </SoftTabs>
    {["read", "requires_validation", "failed"].includes(invoice.status) && <div className="mt-5 flex flex-wrap items-center gap-3"><SoftButton variant="secondary" className="text-xs" disabled={dirty || reprocess.isPending} onClick={() => { if (window.confirm("Relire le document remplace les champs actuels et efface leurs confirmations. L’historique des corrections est conservé. Continuer ?")) reprocess.mutate(); }}>Relire le document</SoftButton><p className="text-xs text-[var(--muted-text)]">Sans décompte de pages supplémentaires.</p>{reprocess.error && <p role="alert" className="text-xs text-[var(--error)]">{reprocess.error.message}</p>}</div>}
  </>;
}
