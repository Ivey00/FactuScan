"use client";

import dynamic from "next/dynamic";
import { ExternalLink } from "lucide-react";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { invoicesApi } from "../api/invoices-api";
import type { InvoiceDetail } from "../types";

const PdfPreview = dynamic(() => import("./pdf-preview"), { ssr: false, loading: () => <p role="status">Chargement de l’aperçu…</p> });

export function InvoicePreview({ invoice, org }: { invoice: InvoiceDetail; org: string }) {
  const url = invoicesApi.fileUrl(org, invoice.id);
  return <SoftCard className="min-w-0"><div className="mb-4 flex items-center justify-between gap-3"><h2 className="font-heading text-lg font-bold">Document original</h2><a href={url} target="_blank" rel="noreferrer" className="soft-focus inline-flex min-h-11 items-center gap-2 rounded-lg text-xs font-medium text-[var(--brand-hover)]">Ouvrir<ExternalLink size={16} /></a></div>
    {invoice.mime_type === "application/pdf" ? <PdfPreview url={url} /> : invoice.mime_type === "image/tiff" ? <p className="py-8 text-sm">Téléchargez l’original pour consulter ce TIFF.</p> : <figure className="max-h-[70vh] overflow-auto rounded-xl">
      {/* Original images are authenticated API resources. */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={url} alt="Facture originale" className="h-auto w-full" />
    </figure>}
  </SoftCard>;
}
