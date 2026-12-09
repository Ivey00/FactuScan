"use client";

import { useRef, useState } from "react";
import Link from "next/link";
import { useDropzone } from "react-dropzone";
import { Camera, FileUp, LoaderCircle, X } from "lucide-react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { useOrganization } from "@/components/layout/app-shell";
import { useClients } from "@/features/clients/hooks/use-clients";
import { useUploadInvoice } from "../hooks/use-invoices";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { fadeUp } from "@/lib/motion";
import { AnimatedProgress } from "@/components/ui/motion";
import { prepareInvoicePhoto } from "../prepare-invoice-photo";

export function InvoiceUpload({ onUploaded }: { onUploaded?: () => void }) {
  const { organization } = useOrganization();
  const clients = useClients(organization.id);
  const [folder, setFolder] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState("");
  const [progress, setProgress] = useState<number | null>(null);
  const [preparingPhoto, setPreparingPhoto] = useState(false);
  const cameraInput = useRef<HTMLInputElement>(null);
  const upload = useUploadInvoice(organization.id);
  const busy = upload.isPending || preparingPhoto;
  const reduce = useReducedMotion();
  const selected = folder || clients.data?.[0]?.id || "";
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: { "application/pdf": [".pdf"], "image/png": [".png"], "image/jpeg": [".jpg", ".jpeg"], "image/tiff": [".tif", ".tiff"] },
    maxSize: 20 * 1024 * 1024, maxFiles: 1, multiple: false, disabled: busy,
    onDropAccepted: (files) => { setFile(files[0]); setFileError(""); upload.reset(); },
    onDropRejected: () => setFileError("Choisissez un PDF, PNG, JPEG ou TIFF de 20 Mo maximum, un fichier à la fois."),
  });
  return <SoftCard>
    <h2 className="font-heading text-lg font-bold">Déposer une facture</h2>
    <p className="mt-2 mb-6 text-sm leading-relaxed text-[var(--muted-text)]">L’original est conservé. La lecture OCR s’effectue en arrière-plan.</p>
    {clients.isPending && <p role="status">Chargement des dossiers…</p>}
    {clients.error && <p role="alert" className="text-sm text-[var(--error)]">{clients.error.message}</p>}
    {clients.data?.length === 0 ? <p className="text-sm">Créez d’abord un <Link href="/clients" className="soft-focus rounded font-semibold text-[var(--brand-hover)] underline">dossier client</Link>.</p> : clients.data && <form className="space-y-5" onSubmit={(event) => {
      event.preventDefault();
      if (file && selected && !busy) {
        setProgress(null);
        upload.mutate({ clientId: selected, file, onProgress: setProgress }, { onSuccess: () => { setFile(null); onUploaded?.(); } });
      }
    }}>
      <div><label htmlFor="upload-folder" className="mb-2 block text-sm font-medium">Dossier client</label>
        <select id="upload-folder" value={selected} disabled={busy} onChange={(event) => setFolder(event.target.value)} className="soft-input soft-focus min-h-12 w-full rounded-2xl bg-[var(--surface)] px-4 text-sm">
          {clients.data.map((client) => <option key={client.id} value={client.id}>{client.name}</option>)}
        </select>
      </div>
      <div className="rounded-2xl border border-border bg-[var(--brand-light)] p-4">
        <input ref={cameraInput} type="file" accept="image/*" capture="environment" className="hidden" aria-label="Photographier une facture" disabled={busy} onChange={async (event) => {
          const photo = event.currentTarget.files?.[0];
          event.currentTarget.value = "";
          if (!photo) return;
          setPreparingPhoto(true);
          setFileError("");
          upload.reset();
          try {
            setFile(await prepareInvoicePhoto(photo));
          } catch {
            setFileError("Impossible de préparer cette photo. Réessayez ou choisissez une image JPEG ou PNG avec le dépôt de fichier.");
          } finally {
            setPreparingPhoto(false);
          }
        }} />
        <SoftButton type="button" variant="outline" disabled={busy} onClick={() => cameraInput.current?.click()} className="w-full gap-2">
          {preparingPhoto ? <LoaderCircle className="animate-spin" size={18} aria-hidden="true" /> : <Camera size={18} aria-hidden="true" />}
          {preparingPhoto ? "Préparation de la photo…" : "Prendre une photo"}
        </SoftButton>
        <p className="mt-2 text-xs leading-relaxed text-[var(--muted-text)]">Sur téléphone, ouvrez la caméra et cadrez toute la facture dans un endroit bien éclairé. La photo sera optimisée en JPEG avant l’envoi. Sur ordinateur, le navigateur peut proposer le choix d’une image.</p>
        {preparingPhoto && <p role="status" className="mt-2 text-xs text-[var(--muted-text)]">Préparation de votre photo en cours…</p>}
      </div>
      <div {...getRootProps()} data-drag-active={isDragActive} className={`upload-zone soft-focus flex min-h-56 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-5 text-center ${isDragActive ? "border-[var(--brand)]" : "border-[var(--muted-text)]/40"}`}>
        <input {...getInputProps({ "aria-label": "Choisir une facture PDF ou image" })} />
        <FileUp aria-hidden="true" className="mb-3 text-[var(--brand-hover)]" size={28} />
        <span className="text-sm font-medium">{isDragActive ? "Déposez le document ici" : "Glissez votre facture ici"}</span>
        <span className="mt-2 text-xs text-[var(--muted-text)]">ou cliquez pour choisir un fichier</span><span className="mt-4 text-xs text-[var(--muted-text)]">PDF, PNG, JPEG, TIFF · 20 Mo maximum</span>
      </div>
      <AnimatePresence initial={false}>{file && <motion.div key={file.name + file.lastModified} variants={fadeUp} initial={reduce ? false : "hidden"} animate="visible" exit={reduce ? undefined : "exit"} className="flex min-w-0 items-center gap-2 rounded-xl border border-border bg-[var(--brand-light)] p-3 text-sm"><span className="min-w-0 flex-1 break-all">{file.name} <span className="text-xs text-[var(--muted-text)]">({(file.size / 1024).toFixed(0)} Ko)</span></span><button type="button" aria-label="Retirer le fichier" disabled={busy} onClick={() => setFile(null)} className="soft-focus flex size-11 shrink-0 items-center justify-center rounded-xl"><X size={18} /></button></motion.div>}</AnimatePresence>
      {(fileError || upload.error) && <p role="alert" className="text-sm text-[var(--error)]">{fileError || upload.error?.message}</p>}
      <SoftButton type="submit" disabled={!file || !selected || busy} className="w-full gap-2">{upload.isPending ? <><LoaderCircle className="animate-spin" aria-hidden="true" />Envoi en cours…</> : "Déposer et lancer la lecture"}</SoftButton>
      {upload.isPending && <div role="status">{progress === null ? <progress aria-label="Envoi du fichier en cours" max={100} className="h-2 w-full accent-[var(--brand-hover)]" /> : <AnimatedProgress label="Progression de l’envoi" value={progress} max={100} />}<p className="mt-2 text-xs text-[var(--muted-text)]">{progress === null ? "Envoi du fichier…" : progress < 100 ? `${progress} % envoyés` : "Fichier envoyé, enregistrement en cours…"}</p></div>}
      {upload.isSuccess && <p role="status" className="text-sm text-[var(--success)]">Facture enregistrée. Retrouvez son état dans la liste.</p>}
      <p className="text-xs leading-relaxed text-[var(--muted-text)]">PDF, PNG, JPEG ou TIFF · 20 Mo · 20 pages maximum par document.</p>
    </form>}
  </SoftCard>;
}
