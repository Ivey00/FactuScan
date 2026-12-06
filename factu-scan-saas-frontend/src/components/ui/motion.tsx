"use client";

import { useEffect, useRef } from "react";
import { animate, motion, useInView, useReducedMotion } from "motion/react";
import { usePathname } from "next/navigation";
import { fadeUp, motionEase, motionTiming } from "@/lib/motion";
import { cn } from "@/lib/utils";

export function PageTransition({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const reduce = useReducedMotion();
  return <motion.div key={pathname} initial={reduce ? false : { opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: motionTiming.page, ease: motionEase }} className="min-w-0">{children}</motion.div>;
}

export function Reveal({ children, className, delay = 0 }: { children: React.ReactNode; className?: string; delay?: number }) {
  const reduce = useReducedMotion();
  return <motion.div className={cn("min-w-0", className)} custom={reduce ? 0 : delay} variants={fadeUp} initial={reduce ? false : "hidden"} animate="visible">
    {children}
  </motion.div>;
}

/** The final value is always exposed to AT. Animation writes only to an aria-hidden node. */
export function AnimatedNumber({ value, options, className }: { value: number; options?: Intl.NumberFormatOptions; className?: string }) {
  const span = useRef<HTMLSpanElement>(null);
  const previous = useRef<number | null>(null);
  const reduce = useReducedMotion();
  const visible = useInView(span, { once: false });
  const formatKey = JSON.stringify(options ?? {});
  useEffect(() => {
    const node = span.current;
    if (!node) return;
    const formatter = new Intl.NumberFormat("fr-FR", JSON.parse(formatKey));
    const target = Number.isFinite(value) ? value : 0;
    if (reduce || !visible || previous.current === target) {
      node.textContent = formatter.format(target);
      if (reduce || visible) previous.current = target;
      return;
    }
    const from = previous.current ?? 0;
    previous.current = target;
    const controls = animate(from, target, { duration: motionTiming.complex, ease: motionEase,
      onUpdate: current => { node.textContent = formatter.format(current); },
      onComplete: () => { node.textContent = formatter.format(target); },
    });
    return () => controls.stop();
  }, [value, reduce, visible, formatKey]);
  const formatted = new Intl.NumberFormat("fr-FR", options).format(Number.isFinite(value) ? value : 0);
  return <span className={cn("tabular-nums", className)}><span className="sr-only">{formatted}</span><span ref={span} aria-hidden="true">{formatted}</span></span>;
}

export function AnimatedProgress({ value, max, label }: { value: number; max: number; label: string }) {
  const reduce = useReducedMotion();
  const percentage = max > 0 ? Math.min(100, Math.max(0, value / max * 100)) : 0;
  return <div role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={value} className="mt-4 h-2 overflow-hidden rounded-full bg-muted">
    <motion.div className="h-full origin-left rounded-full bg-[var(--brand)]" initial={reduce ? false : { scaleX: 0 }} animate={{ scaleX: percentage / 100 }} transition={{ duration: motionTiming.complex, ease: motionEase }} />
  </div>;
}

export function OcrScanner({ processing }: { processing: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  const visible = useInView(ref);
  return <div className="flex items-center gap-4" role="status">
    <div ref={ref} aria-hidden="true" data-processing={processing} className={cn("scan-document", processing && visible && "is-scanning")}><span /><span /><span /><i /></div>
    <div><p className="text-sm font-semibold">{processing ? "Lecture OCR en cours…" : "En attente de traitement"}</p><p className="mt-1 text-xs text-[var(--muted-text)]">{processing ? "FactuScan analyse le document. Vous pouvez continuer à travailler." : "Le document est enregistré. La lecture démarrera dès qu’un worker sera disponible."}</p></div>
  </div>;
}
