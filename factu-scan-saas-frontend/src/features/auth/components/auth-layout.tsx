import Link from "next/link";
import { FileScan, ScanLine, ShieldCheck, Layers3 } from "lucide-react";
import { AppearanceButton } from "@/components/layout/appearance-button";

const features = [
  { Icon: ScanLine, label: "Lecture et extraction des factures" },
  { Icon: Layers3, label: "Un dossier pour chaque client" },
  { Icon: ShieldCheck, label: "Un espace dédié à votre organisation" },
];

export function AuthLayout({ children }: { children: React.ReactNode }) {
  return <main className="mx-auto flex min-h-dvh w-full max-w-7xl flex-col px-5 py-8 sm:px-10 lg:px-16">
    <div className="flex items-center justify-between gap-4"><Link href="/login" className="soft-focus inline-flex w-fit items-center gap-3 rounded-xl text-xl font-bold" aria-label="FactuScan, accueil">
      <span className="icon-tile flex size-12 items-center justify-center rounded-2xl text-[var(--brand-hover)]"><FileScan aria-hidden="true" size={26} /></span>
      <span className="font-heading">Factu<span className="text-[var(--brand-hover)]">Scan</span></span>
    </Link><AppearanceButton /></div>
    <div className="grid flex-1 items-center gap-12 py-10 lg:grid-cols-2 lg:gap-20">
      <aside className="bento-card hidden px-8 py-12 lg:block xl:px-10">
        <span className="text-xs font-bold tracking-[0.2em] text-[var(--muted-text)]">MOINS DE SAISIE. PLUS DE CLARTÉ.</span>
        <h1 className="font-heading mt-6 max-w-lg text-4xl leading-[1.25] font-semibold xl:text-5xl tracking-tight">Vos factures méritent<br /><span className="text-[var(--brand-hover)]">toute votre attention.</span><br />Pas tout votre temps.</h1>
        <p className="mt-6 max-w-md text-lg leading-relaxed text-[var(--muted-text)]">Un espace pour simplifier le quotidien de votre cabinet, de la facture à l’écriture comptable.</p>
        <ul className="mt-10 space-y-5 border-t border-border pt-6">{features.map(({ Icon, label }) => <li key={label} className="flex items-center gap-4 text-sm"><Icon size={22} className="text-[var(--brand-hover)]" aria-hidden="true" />{label}</li>)}</ul>
      </aside>
      <div className="mx-auto w-full max-w-md lg:ml-auto">{children}</div>
    </div>
    <footer className="flex flex-wrap justify-between gap-2 text-xs text-[var(--muted-text)]"><span>FactuScan · Votre comptabilité, au clair.</span><span>Conçu pour les cabinets et les PME.</span></footer>
  </main>;
}
