"use client";

import { useEffect } from "react";
import { useFieldArray, useForm } from "react-hook-form";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { fieldLabels } from "@/features/invoices/copy";
import type { CorrectionRequest, EditableFields, ReviewField, ReviewView } from "../types";
import type { ExtractedFields } from "@/types/api";
import { FieldOrigin } from "./field-origin";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";

type FormValues = { fields: EditableFields; confirmed: Record<ReviewField, boolean> };
const names = [...Object.keys(fieldLabels), "vat"] as ReviewField[];

export function ReviewForm({ review, sources, busy, onSave, onDirtyChange, children }: {
  review: ReviewView; sources: ExtractedFields; busy: boolean; onSave: (values: CorrectionRequest) => void;
  onDirtyChange?: (dirty: boolean) => void;
  children: (dirty: boolean) => React.ReactNode;
}) {
  const readonly = review.status !== "read" && review.status !== "requires_validation";
  const { register, control, setValue, handleSubmit, formState: { isDirty } } = useForm<FormValues>({
    defaultValues: { fields: review.fields, confirmed: Object.fromEntries(names.map(name => [name, review.confirmed_fields.includes(name)])) as Record<ReviewField, boolean> },
  });
  const vat = useFieldArray({ control, name: "fields.vat" });
  useEffect(() => { onDirtyChange?.(isDirty); }, [isDirty, onDirtyChange]);
  useEffect(() => () => onDirtyChange?.(false), [onDirtyChange]);
  const unconfirm = (name: ReviewField) => setValue(`confirmed.${name}`, false, { shouldDirty: true });
  function confirmation(name: ReviewField) {
    return <label className="mt-1 flex min-h-11 cursor-pointer items-center gap-3 text-xs"><input type="checkbox" {...register(`confirmed.${name}`)} className="size-5 shrink-0 accent-[var(--brand-hover)]" />Vérifié sur l’original</label>;
  }
  return <SoftTabs defaultValue={readonly || review.confirmed_fields.length === 8 ? "validation" : "identity"} className="mt-4 min-w-0">
    <SoftTabsList aria-label="Groupes de champs"><SoftTabsTrigger value="identity">Identité</SoftTabsTrigger><SoftTabsTrigger value="amounts">Montants</SoftTabsTrigger><SoftTabsTrigger value="validation">Validation{review.issues.length ? " · " + review.issues.length : ""}</SoftTabsTrigger></SoftTabsList>
    <form id="invoice-review" onSubmit={handleSubmit(values => onSave({ revision: review.revision, fields: values.fields, confirmed_fields: names.filter(name => values.confirmed[name]) }))}>
        <SoftTabsContent value="identity" keepMounted><fieldset disabled={readonly || busy} className="grid min-w-0 gap-3 sm:grid-cols-2">
        {Object.entries(fieldLabels).filter(([key]) => !key.startsWith("amount_")).map(([key, label]) => {
          const name = key as keyof typeof fieldLabels;
          return <div key={name} className={name === "supplier" ? "min-w-0 sm:col-span-2" : "min-w-0"}>
            <label htmlFor={`review-${name}`} className="mb-2 block text-sm font-medium">{label}</label>
            <SoftInput className="disabled:opacity-100" id={`review-${name}`} type={name === "invoice_date" ? "date" : "text"} inputMode={name.startsWith("amount_") ? "decimal" : undefined} maxLength={name === "ice" ? 32 : name === "currency" ? 3 : 255}
              {...register(`fields.${name}`, { onChange: () => unconfirm(name) })} />
            <FieldOrigin field={sources[name]} confirmed={review.confirmed_fields.includes(name)} />
            {confirmation(name)}
          </div>;
        })}
        </fieldset></SoftTabsContent>
        <SoftTabsContent value="amounts" keepMounted><fieldset disabled={readonly || busy} className="grid min-w-0 gap-3 sm:grid-cols-2">
        {(["amount_ht", "amount_ttc"] as const).map(name => <div key={name} className="min-w-0"><label htmlFor={`review-${name}`} className="mb-2 block text-sm font-medium">{fieldLabels[name]}</label><SoftInput className="disabled:opacity-100" id={`review-${name}`} inputMode="decimal" maxLength={40} {...register(`fields.${name}`, { onChange: () => unconfirm(name) })} /><FieldOrigin field={sources[name]} confirmed={review.confirmed_fields.includes(name)} />{confirmation(name)}</div>)}
        <div className="min-w-0 sm:col-span-2"><h3 className="mb-3 text-sm font-semibold">TVA par taux</h3>
          <div className="space-y-4">{vat.fields.map((group, index) => <div key={group.id} className="grid min-w-0 grid-cols-2 gap-3">
            <div><label htmlFor={`vat-rate-${index}`} className="mb-2 block text-xs">Taux (%)</label><SoftInput className="disabled:opacity-100" id={`vat-rate-${index}`} inputMode="decimal" maxLength={12} {...register(`fields.vat.${index}.rate`, { onChange: () => unconfirm("vat") })} /></div>
            <div><label htmlFor={`vat-amount-${index}`} className="mb-2 block text-xs">Montant TVA</label><SoftInput className="disabled:opacity-100" id={`vat-amount-${index}`} inputMode="decimal" maxLength={40} {...register(`fields.vat.${index}.amount`, { onChange: () => unconfirm("vat") })} /></div>
            {sources.vat[index] && <div className="col-span-2"><FieldOrigin field={sources.vat[index].amount} confirmed={review.confirmed_fields.includes("vat")} /></div>}
            {!readonly && <button type="button" className="soft-focus col-span-2 min-h-11 justify-self-start rounded-lg px-2 text-xs text-[var(--error)]" onClick={() => { vat.remove(index); unconfirm("vat"); }}>Supprimer ce taux</button>}
          </div>)}</div>
          {!readonly && <SoftButton type="button" variant="secondary" className="mt-3 text-sm" disabled={vat.fields.length >= 20} onClick={() => { vat.append({ rate: "", amount: "" }); unconfirm("vat"); }}>Ajouter un taux de TVA</SoftButton>}
          {confirmation("vat")}
        </div>
      </fieldset></SoftTabsContent>
      {!readonly && <div className="mt-5"><SoftButton type="submit" disabled={busy || !isDirty}>{busy ? "Enregistrement…" : "Enregistrer la vérification"}</SoftButton><p className="mt-3 text-xs text-[var(--muted-text)]">{isDirty ? "Modifications non enregistrées. Enregistrez avant de valider." : "Les valeurs enregistrées sont à jour."}</p></div>}
    </form>
    <SoftTabsContent value="validation" keepMounted>{children(isDirty)}</SoftTabsContent>
  </SoftTabs>;
}
