"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Download, Pencil, Trash2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useClients } from "@/features/clients/hooks/use-clients";
import { useInvoiceLifecycle } from "../hooks/use-invoice-lifecycle";
import { invoicesApi } from "../api/invoices-api";
import type { InvoiceDetail } from "../types";

export function InvoiceActions({ org, invoice, dirty, onEditFields }: { org: string; invoice: InvoiceDetail; dirty: boolean; onEditFields: () => void }) {
  const router = useRouter();
  const { update, remove } = useInvoiceLifecycle(org, invoice.id);
  const clients = useClients(org);
  const [dialog, setDialog] = useState<"edit" | "delete" | null>(null);
  const [name, setName] = useState(invoice.original_filename);
  const [folder, setFolder] = useState(invoice.client_folder_id);
  const [reason, setReason] = useState("");
  const busy = update.isPending || remove.isPending;
  const locked = invoice.status === "validated" || invoice.status === "pending";
  return <div><div className="flex flex-wrap gap-3">
    <SoftButton variant="secondary" className="gap-2 text-sm" disabled={dirty || busy} onClick={() => { setName(invoice.original_filename); setFolder(invoice.client_folder_id); update.reset(); setDialog("edit"); }}><Pencil size={17} />Modifier</SoftButton>
    <a href={invoicesApi.fileUrl(org, invoice.id, true)} className="soft-button soft-focus inline-flex min-h-12 items-center gap-2 rounded-2xl px-4 text-sm font-semibold"><Download size={17} />Original</a>
    <SoftButton variant="secondary" className="gap-2 text-sm text-[var(--error)]" disabled={dirty || busy} onClick={() => { remove.reset(); setReason(""); setDialog("delete"); }}><Trash2 size={17} />Supprimer</SoftButton>
  </div>{dirty && <p className="mt-2 text-xs text-[var(--muted-text)]">Enregistrez d’abord les corrections en cours.</p>}
    <Dialog open={dialog === "edit"} onOpenChange={open => { if (!busy && !open) setDialog(null); }}><DialogContent className="soft-card p-6 sm:max-w-lg"><DialogTitle>Modifier le document</DialogTitle><DialogDescription>Renommez le fichier ou changez son dossier client. L’original et les données extraites restent conservés.</DialogDescription>
      {locked ? <p className="text-sm">{invoice.status === "validated" ? "Rouvrez la facture dans Vérification avant de modifier ses informations." : "Attendez la fin du traitement pour modifier les informations."}</p> : <form className="space-y-4" onSubmit={event => { event.preventDefault(); update.mutate({ revision: invoice.revision, original_filename: name.trim(), client_folder_id: folder }, { onSuccess: () => setDialog(null) }); }}>
        <div><label htmlFor="invoice-name" className="mb-2 block text-sm">Nom du document</label><SoftInput id="invoice-name" maxLength={255} required value={name} onChange={event => setName(event.target.value)} /></div>
        <div><label htmlFor="invoice-folder" className="mb-2 block text-sm">Dossier client</label><select id="invoice-folder" className="soft-input soft-focus min-h-12 w-full rounded-2xl bg-[var(--surface)] px-4 text-sm" value={folder} onChange={event => setFolder(event.target.value)}>{clients.data?.map(client => <option key={client.id} value={client.id}>{client.name}</option>)}</select></div>
        {clients.error && <p role="alert" className="text-sm">{clients.error.message}</p>}{update.error && <p role="alert" className="text-sm text-[var(--error)]">{update.error.message}</p>}
        <div className="flex flex-wrap gap-3"><SoftButton type="submit" disabled={busy || !name.trim() || !clients.data?.length}>Enregistrer les informations</SoftButton><SoftButton variant="secondary" type="button" onClick={() => setDialog(null)} disabled={busy}>Annuler</SoftButton></div>
      </form>}
      <SoftButton variant="secondary" className="text-sm" onClick={() => { setDialog(null); onEditFields(); }}>Corriger les champs extraits</SoftButton>
    </DialogContent></Dialog>
    <Dialog open={dialog === "delete"} onOpenChange={open => { if (!busy && !open) setDialog(null); }}><DialogContent className="soft-card p-6 sm:max-w-lg"><DialogTitle>Supprimer cette facture ?</DialogTitle><DialogDescription>La facture sera retirée des listes, de la validation et des prochains exports. L’original et l’historique restent conservés. Les pages déjà utilisées ne sont pas remboursées.</DialogDescription>
      <p className="text-sm font-semibold break-all">{invoice.original_filename}</p><label htmlFor="invoice-delete-reason" className="text-sm">Motif de suppression</label><SoftInput id="invoice-delete-reason" value={reason} maxLength={500} onChange={event => setReason(event.target.value)} disabled={busy} />
      {remove.error && <p role="alert" className="text-sm text-[var(--error)]">{remove.error.message}</p>}
      <div className="flex flex-wrap gap-3"><SoftButton variant="secondary" disabled={busy} onClick={() => setDialog(null)}>Annuler</SoftButton><SoftButton className="bg-[var(--danger-button)] hover:bg-[var(--danger-pressed)]" disabled={busy || reason.trim().length < 5} onClick={() => remove.mutate({ revision: invoice.revision, reason }, { onSuccess: () => { setDialog(null); router.replace("/invoices"); } })}>{busy ? "Suppression…" : "Confirmer la suppression"}</SoftButton></div>
    </DialogContent></Dialog>
  </div>;
}
