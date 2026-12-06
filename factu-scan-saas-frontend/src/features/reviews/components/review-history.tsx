"use client";

import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { fieldLabels } from "@/features/invoices/copy";
import { useReviewHistory } from "../hooks/use-review";

const labels: Record<string, string> = { correction: "Correction", confirmation: "Confirmation des champs", recheck: "Contrôles relancés", validation: "Validation", reopen: "Réouverture", rejection: "Document écarté", reprocess: "Nouvelle lecture demandée", metadata_update: "Informations du document modifiées", deletion: "Suppression de l’espace de travail" };
const changeLabels = { ...fieldLabels, original_filename: "Nom du document", client_folder_id: "Dossier client" };
function valueText(value: unknown): string {
  if (Array.isArray(value)) return value.map(group => `${group.rate} % : ${valueText(group.amount)}`).join(" ; ") || "Aucun taux";
  if (value && typeof value === "object" && "label" in value && typeof value.label === "string") return value.label;
  if (value && typeof value === "object" && "value" in value) return String(value.value ?? "Manquant");
  return String(value ?? "Manquant");
}
export function ReviewHistory({ org, id }: { org: string; id: string }) {
  const [page, setPage] = useState(1);
  const history = useReviewHistory(org, id, page);
  return <SoftCard><h2 className="font-heading text-lg font-bold">Historique de vérification</h2>
    {history.isPending && <p role="status" className="mt-4 text-sm">Chargement de l’historique…</p>}
    {history.error && <p role="alert" className="mt-4 text-sm">{history.error.message}</p>}
    {history.data && <><ol className="mt-5 space-y-5">{history.data.items.map(event => <li key={event.id} className="border-l-2 border-[var(--brand-hover)]/30 pl-4 text-sm"><p className="font-semibold">{labels[event.action] ?? event.action}</p><p className="mt-1 text-xs text-[var(--muted-text)]">{event.actor_name} · {new Date(event.created_at).toLocaleString("fr-FR")} · Révision {event.revision}</p>{event.reason && <p className="mt-2 break-words">{event.reason}</p>}{event.changes.map(change => <p key={change.field} className="mt-2 break-words text-xs"><span className="font-semibold">{changeLabels[change.field as keyof typeof changeLabels] ?? "TVA"}</span> : {valueText(change.old_value)} → {valueText(change.new_value)}</p>)}</li>)}</ol>{!history.data.total && <p className="mt-4 text-sm text-[var(--muted-text)]">Aucune vérification humaine enregistrée.</p>}
      {history.data.total > 10 && <div className="mt-5 flex flex-wrap items-center gap-3"><SoftButton variant="secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span className="text-xs">Page {page}</span><SoftButton variant="secondary" disabled={page * 10 >= history.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div>}</>}
  </SoftCard>;
}
