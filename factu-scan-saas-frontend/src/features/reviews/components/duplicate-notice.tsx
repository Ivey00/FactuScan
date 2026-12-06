"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { StatusPill } from "@/features/invoices/components/status-pill";
import { useReviewDuplicates } from "../hooks/use-review";
import type { ReviewView } from "../types";

export function DuplicateNotice({ review }: { review: ReviewView }) {
  const { organization } = useOrganization();
  const [page, setPage] = useState(1);
  const duplicates = useReviewDuplicates(organization.id, review.invoice_id, review.revision, page);
  return <div className="mb-5 rounded-2xl border border-[var(--warning-border)]/40 p-4 text-sm" data-testid="duplicate-notice">
    <h3 className="font-semibold">Validation bloquée : doublon détecté</h3>
    <p className="mt-2 leading-relaxed">Un document du même fournisseur porte déjà ce numéro. Comparez les copies, gardez l’original et utilisez « Écarter ce document » sur la copie en double, avec un motif. Les fichiers et l’historique sont conservés.</p>
    <p className="mt-2 text-xs text-[var(--muted-text)]">S’il s’agit de factures différentes, vérifiez le fournisseur et le numéro sur les originaux avant de corriger. Cochez les confirmations et enregistrez à nouveau après une correction.</p>
    {duplicates.isPending && <p role="status" className="mt-3 text-xs">Recherche des documents correspondants…</p>}
    {duplicates.error && <div className="mt-3"><p role="alert" className="text-xs">{duplicates.error.message}</p><SoftButton variant="secondary" className="mt-3 text-xs" onClick={() => duplicates.refetch()}>Réessayer</SoftButton></div>}
    {duplicates.data && <><p className="mt-4 text-xs font-semibold">{duplicates.data.total} autre(s) document(s) correspondant(s)</p>
      <ul className="mt-2 space-y-3">{duplicates.data.items.map(invoice => <li key={invoice.id} className="border-t border-[var(--text)]/10 pt-2"><Link href={`/invoices/${invoice.id}`} className="soft-focus inline-flex min-h-11 max-w-full items-center gap-2 rounded-lg py-2 font-medium break-all text-[var(--brand-hover)]">{invoice.original_filename}<ArrowRight size={15} className="shrink-0" /></Link><div className="flex flex-wrap items-center gap-3 text-xs"><StatusPill status={invoice.status} /><span>Déposée le {new Date(invoice.created_at).toLocaleDateString("fr-FR")}</span></div></li>)}</ul>
      {duplicates.data.total > 5 && <div className="mt-4 flex flex-wrap items-center gap-3"><SoftButton variant="secondary" className="text-xs" disabled={page === 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span className="text-xs">Page {page}</span><SoftButton variant="secondary" className="text-xs" disabled={page * 5 >= duplicates.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div>}
      <p className="mt-4 text-xs font-medium">Après résolution, cliquez sur « Relancer les contrôles » pour actualiser le blocage.</p>
    </>}
  </div>;
}
