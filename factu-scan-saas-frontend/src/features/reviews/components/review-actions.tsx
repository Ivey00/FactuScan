"use client";

import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import type { ReviewAction, ReviewView } from "../types";
import { DuplicateNotice } from "./duplicate-notice";

export function ReviewActions({ review, busy, dirty, onAction }: { review: ReviewView; busy: boolean; dirty: boolean; onAction: (action: ReviewAction, reason?: string) => void }) {
  const [reason, setReason] = useState("");
  const [showReason, setShowReason] = useState(false);
  const closed = review.status === "validated" || review.status === "rejected";
  const duplicate = review.issues.some(issue => issue.code === "duplicate");
  const blocked = busy || dirty || review.confirmed_fields.length !== 8 || review.issues.length > 0;
  const explanation = busy ? "Une opération est en cours…" : dirty ? "Enregistrez les modifications et confirmations avant de valider." :
    review.confirmed_fields.length !== 8 ? `${review.confirmed_fields.length}/8 confirmations enregistrées. Vérifiez et confirmez chaque champ, puis enregistrez.` :
    review.issues.length ? `8/8 confirmations enregistrées. ${duplicate ? "La validation reste bloquée par un doublon : consultez les documents ci-dessus." : `${review.issues.length} contrôle(s) bloquant(s) à résoudre dans la liste ci-dessous.`}` :
    "8/8 confirmations enregistrées. Aucun contrôle bloquant : la facture peut être validée.";
  return <div className="mt-6 border-t border-[var(--text)]/10 pt-6">
    {!closed && !dirty && duplicate && <DuplicateNotice review={review} />}
    {!closed && <p id="validation-availability" role="status" className={`mb-4 text-sm leading-relaxed ${review.issues.length && !dirty ? "text-[var(--warning)]" : "text-[var(--muted-text)]"}`}>{explanation}</p>}
    {!closed && <div className="flex flex-wrap gap-3"><SoftButton aria-describedby="validation-availability" disabled={blocked} onClick={() => onAction("validate")}>Valider la facture</SoftButton><SoftButton variant="secondary" disabled={busy || dirty} onClick={() => onAction("revalidate")}>Relancer les contrôles</SoftButton></div>}
    {!closed && <p className="mt-3 text-xs leading-relaxed text-[var(--muted-text)]">La validation exige les huit confirmations enregistrées et aucun contrôle bloquant. Un montant calculé doit aussi être comparé à l’original.</p>}
    <button type="button" className="soft-focus mt-3 min-h-11 rounded-lg px-2 text-sm text-[var(--brand-hover)]" disabled={busy || dirty} onClick={() => setShowReason(!showReason)}>{closed ? "Rouvrir la facture" : "Écarter ce document"}</button>
    {showReason && <div className="mt-3"><label htmlFor="review-reason" className="mb-2 block text-sm">Motif (obligatoire)</label><SoftInput id="review-reason" value={reason} maxLength={500} onChange={event => setReason(event.target.value)} /><p className="mt-3 text-xs text-[var(--muted-text)]">{closed ? "La réouverture retire la facture des prochains exports et demande une nouvelle validation." : "Le document et son historique sont conservés. Une facture écartée ne bloque plus son original comme doublon."}</p><SoftButton variant="secondary" className="mt-4" disabled={busy || reason.trim().length < 5} onClick={() => onAction(closed ? "reopen" : "reject", reason)}>{closed ? "Confirmer la réouverture" : "Confirmer la mise à l’écart"}</SoftButton></div>}
  </div>;
}
