"use client";

import { useState } from "react";
import { Check, Moon, Palette, Sun } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { appearanceColors } from "@/lib/appearance";
import { useAppearance } from "@/lib/use-appearance";

export function AppearanceButton() {
  const [open, setOpen] = useState(false);
  const { mode, color, setAppearance } = useAppearance();
  return <>
    <button type="button" aria-label="Personnaliser l’apparence" title="Apparence" onClick={() => setOpen(true)} className="soft-button soft-focus flex size-11 shrink-0 items-center justify-center rounded-2xl text-[var(--brand-hover)]"><Palette size={20} aria-hidden="true" /></button>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent showCloseButton={false} className="max-h-[90dvh] overflow-y-auto rounded-3xl bg-[var(--surface)] p-6 text-[var(--text)] sm:max-w-lg">
        <DialogHeader><DialogTitle className="font-heading text-2xl font-bold">Votre apparence</DialogTitle><DialogDescription className="mt-2 text-base text-[var(--muted-text)]">Choisissez votre ambiance et votre couleur. Votre choix est conservé sur cet appareil.</DialogDescription></DialogHeader>
        <fieldset className="mt-2"><legend className="mb-3 text-base font-semibold">Mode d’affichage</legend>
          <div className="grid grid-cols-2 gap-3">{([{ id: "light", label: "Clair", Icon: Sun }, { id: "dark", label: "Sombre", Icon: Moon }] as const).map(item => <button key={item.id} type="button" aria-pressed={mode === item.id} onClick={() => setAppearance({ mode: item.id, color })} className={`soft-focus flex min-h-14 items-center justify-center gap-2 rounded-2xl border-2 text-base ${mode === item.id ? "border-[var(--brand-hover)] text-[var(--brand-hover)] bg-[var(--brand-light)]" : "border-[var(--border)] bg-[var(--surface)]"}`}><item.Icon size={20} aria-hidden="true" />{item.label}</button>)}</div>
        </fieldset>
        <fieldset className="mt-3"><legend className="mb-3 text-base font-semibold">Couleur</legend>
          <div className="grid grid-cols-2 gap-3">{appearanceColors.map(item => <button key={item.id} type="button" aria-pressed={color === item.id} onClick={() => setAppearance({ mode, color: item.id })} className={`soft-focus flex min-h-14 items-center gap-2 rounded-2xl border-2 px-3 text-left text-base ${color === item.id ? "border-[var(--brand-hover)] bg-[var(--brand-light)]" : "border-[var(--border)] bg-[var(--surface)]"}`}><span className="size-5 shrink-0 rounded-full" style={{ backgroundColor: item.swatch }} aria-hidden="true" /><span className="flex-1">{item.label}</span>{color === item.id && <Check size={18} className="shrink-0 text-[var(--brand-hover)]" aria-hidden="true" />}</button>)}</div>
        </fieldset>
        <SoftButton variant="secondary" className="mt-3 justify-self-end" onClick={() => setOpen(false)}>Terminer</SoftButton>
      </DialogContent>
    </Dialog>
  </>;
}
