import { SoftCard } from "@/components/ui/soft/soft-card";
import type { ExtractedField, ExtractedFields } from "../types";
import { fieldLabels } from "../copy";
import { formatAmount, formatInvoiceDate } from "@/lib/formatters";

function FieldValue({ label, field, display }: { label: string; field: ExtractedField; display?: string }) {
  const missing = field.value === null;
  const provenance = missing ? "Manquant" : field.source === "human" ? "Corrigé manuellement" : field.source === "inferred" ? "Calculé · à valider" : field.source === "pdf_text" ? "Extrait du PDF" : field.source === "ocr" ? "Extrait par OCR" : "Extrait · source non enregistrée";
  return <div className="border-b border-[var(--text)]/10 py-4 last:border-0"><dt className="text-xs text-[var(--muted-text)]">{label}</dt><dd className="mt-2"><div className="flex flex-wrap items-baseline justify-between gap-2"><span className="font-medium break-all tabular-nums">{display ?? field.value ?? "Non détecté"}</span>{!missing && field.source !== "human" && <span className="text-xs text-[var(--muted-text)]">Confiance {Math.round(field.confidence * 100)} %</span>}</div><span className={`mt-2 block text-xs ${field.source === "inferred" ? "text-[var(--warning)]" : "text-[var(--muted-text)]"}`}>{provenance}</span>{field.evidence && <details className="mt-2 text-xs text-[var(--muted-text)]"><summary className="soft-focus w-fit cursor-pointer rounded py-1">Éléments détectés</summary><p className="mt-2 break-words">{field.evidence}</p></details>}</dd></div>;
}

export function ExtractionFields({ fields }: { fields: ExtractedFields }) {
  return <SoftCard><h2 className="font-heading text-lg font-bold">Champs extraits</h2><p className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]">Scores indicatifs tenant compte de la source, des libellés, de la disposition et des ambiguïtés. Un montant manquant ou nettement moins fiable peut être calculé à partir des autres totaux : il est signalé « Calculé · à valider ». L’arithmétique ne remplace pas la vérification du document original.</p>
    <dl className="mt-4">{Object.entries(fieldLabels).map(([key, label]) => {
      const field = fields[key as keyof typeof fieldLabels];
      const display = key.startsWith("amount_") ? formatAmount(field.value) : key === "invoice_date" ? formatInvoiceDate(field.value) : undefined;
      return <FieldValue key={key} label={label} field={field} display={display} />;
    })}
      {fields.vat.map((group) => <FieldValue key={group.rate} label={`TVA ${group.rate} %`} field={group.amount} display={formatAmount(group.amount.value)} />)}
    </dl>
  </SoftCard>;
}
