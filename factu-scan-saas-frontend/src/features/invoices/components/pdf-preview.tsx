"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import { ChevronLeft, ChevronRight, Minus, Plus } from "lucide-react";
import { SoftButton } from "@/components/ui/soft/soft-button";

pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).toString();

export default function PdfPreview({ url }: { url: string }) {
  const container = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(300);
  const [pages, setPages] = useState(0);
  const [page, setPage] = useState(1);
  const [zoom, setZoom] = useState(1);
  const options = useMemo(() => ({ withCredentials: true }), []);
  useEffect(() => {
    const element = container.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(100, Math.floor(entry.contentRect.width))));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return <>
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3 text-xs">
      <div className="flex items-center gap-2"><SoftButton variant="secondary" aria-label="Page précédente" className="min-h-11 px-3" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft size={18} /></SoftButton><span aria-live="polite">Page {page} / {pages || "…"}</span><SoftButton variant="secondary" aria-label="Page suivante" className="min-h-11 px-3" disabled={!pages || page >= pages} onClick={() => setPage(page + 1)}><ChevronRight size={18} /></SoftButton></div>
      <div className="flex items-center gap-2"><SoftButton variant="secondary" aria-label="Réduire le zoom" className="min-h-11 px-3" disabled={zoom <= 0.5} onClick={() => setZoom(Math.max(0.5, zoom - 0.25))}><Minus size={18} /></SoftButton><span className="tabular-nums">{Math.round(zoom * 100)} %</span><SoftButton variant="secondary" aria-label="Agrandir le zoom" className="min-h-11 px-3" disabled={zoom >= 2} onClick={() => setZoom(Math.min(2, zoom + 0.25))}><Plus size={18} /></SoftButton></div>
    </div>
    <div ref={container} className="max-h-[75vh] w-full overflow-auto rounded-xl border border-[var(--text)]/15">
      <Document file={url} options={options} suspense={false} onLoadSuccess={({ numPages }) => setPages(numPages)}
        loading={<p role="status" className="p-5 text-sm">Chargement du PDF…</p>}
        error={<p role="alert" className="p-5 text-sm text-[var(--error)]">Aperçu PDF indisponible. Vous pouvez télécharger l’original.</p>}>
        <Page pageNumber={page} width={Math.max(100, width - 2) * zoom} renderAnnotationLayer={false} renderTextLayer={false}
          loading={<p role="status" className="p-5 text-sm">Affichage de la page…</p>}
          error={<p role="alert" className="p-5 text-sm text-[var(--error)]">Cette page ne peut pas être affichée.</p>} />
      </Document>
    </div>
  </>;
}
