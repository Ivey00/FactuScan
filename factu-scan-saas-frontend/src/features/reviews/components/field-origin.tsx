import type { ExtractedField } from "@/types/api";

export function FieldOrigin({ field, confirmed }: { field: ExtractedField; confirmed: boolean }) {
  const label = !field.value ? "Manquant" : field.source === "human" ? "Corrigé manuellement" : field.source === "inferred" ? `Calculé · ${confirmed ? "confirmé" : "à valider"}` : field.source === "pdf_text" ? "Extrait du PDF" : field.source === "ocr" ? "Extrait par OCR" : "Source non enregistrée";
  return <><p className={`mt-2 text-xs ${field.source === "inferred" && !confirmed ? "text-[var(--warning)]" : "text-[var(--muted-text)]"}`}>{label}{field.value && field.source !== "human" ? ` · Confiance ${Math.round(field.confidence * 100)} %` : ""}</p>
    {field.source === "inferred" && field.evidence && <details className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]"><summary className="soft-focus min-h-11 cursor-pointer rounded-lg py-3">Voir le calcul et la lecture initiale</summary><p className="mt-2 break-words">{field.evidence}</p></details>}</>;
}
