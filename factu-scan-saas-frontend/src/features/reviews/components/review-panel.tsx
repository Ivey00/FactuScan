"use client";

import { useState } from "react";
import { ApiError } from "@/lib/api-client";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { fieldLabels } from "@/features/invoices/copy";
import { useReview, useReviewCommand } from "../hooks/use-review";
import { ReviewActions } from "./review-actions";
import { ReviewForm } from "./review-form";
import type { ExtractedFields } from "@/types/api";

export function ReviewPanel({ org, id, sources, onDirtyChange }: { org: string; id: string; sources: ExtractedFields; onDirtyChange?: (dirty: boolean) => void }) {
  const result = useReview(org, id);
  const command = useReviewCommand(org, id);
  const [reload, setReload] = useState(0);
  if (result.isPending) return <p role="status">Chargement de la vérification…</p>;
  if (result.error) return <SoftCard><p role="alert">{result.error.message}</p><SoftButton className="mt-4" onClick={() => result.refetch()}>Réessayer</SoftButton></SoftCard>;
  const review = result.data;
  const invalidFields = command.error instanceof ApiError ? [...new Set(command.error.fields.map(path => {
    const field = path.split(".")[1];
    return fieldLabels[field as keyof typeof fieldLabels] ?? "TVA par taux";
  }))] : [];
  return <SoftCard><h2 className="font-heading text-lg font-bold">Vérification de la facture</h2><p className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]">Comparez l’identité et les montants à l’original, puis enregistrez les confirmations. Vos corrections sont conservées entre les onglets.</p>
    {review.approval && <p className="mt-4 text-sm text-[var(--success)]">Validée par {review.approval.actor_name} le {new Date(review.approval.approved_at).toLocaleString("fr-FR")}.</p>}
    {review.status === "rejected" && <p className="mt-4 text-sm">Document écarté des validations et exports.</p>}
    <ReviewForm key={`${review.revision}-${reload}`} review={review} sources={sources} busy={command.isPending} onDirtyChange={onDirtyChange} onSave={save => command.mutate({ save })}>{dirty => <><ReviewActions review={review} dirty={dirty} busy={command.isPending} onAction={(action, reason) => command.mutate({ action, reason, revision: review.revision })} />
      {!!review.issues.length && review.status !== "rejected" && <div className="mt-5 border-t border-[var(--text)]/10 pt-4"><h3 className="text-sm font-semibold">Contrôles à résoudre</h3><ul className="mt-3 space-y-3">{review.issues.map((issue, index) => <li key={issue.code + "-" + index} className="border-l-2 border-[var(--warning-border)] pl-3 text-xs leading-relaxed"><span className="font-semibold">{fieldLabels[issue.field as keyof typeof fieldLabels] ?? "TVA"} : </span>{issue.message}</li>)}</ul></div>}
    </>}</ReviewForm>
    {command.error && <div className="mt-4"><p role="alert" className="text-sm text-[var(--error)]">{command.error.message}{invalidFields.length ? ` Champs : ${invalidFields.join(", ")}.` : ""}</p><SoftButton className="mt-3 text-sm" variant="secondary" onClick={async () => { if (window.confirm("Recharger les valeurs enregistrées et abandonner les modifications locales ?")) { const updated = await result.refetch(); if (updated.isSuccess) { command.reset(); setReload(reload + 1); } } }}>Recharger les valeurs enregistrées</SoftButton></div>}
  </SoftCard>;
}
