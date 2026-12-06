"use client";

import { useState } from "react";
import Link from "next/link";
import { FolderOpen, Pencil, Trash2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import type { ClientView } from "@/types/api";
import { useDeleteClient, useRenameClient } from "../hooks/use-clients";

export function ClientCard({ client, canManage }: { client: ClientView; canManage: boolean }) {
  const [editing, setEditing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [name, setName] = useState(client.name);
  const rename = useRenameClient(client.organization_id);
  const remove = useDeleteClient(client.organization_id);
  return <SoftCard className="action-card h-full">
    <div className="flex min-w-0 items-center gap-3"><span className="icon-tile"><FolderOpen aria-hidden="true" size={22} /></span><h2 className="min-w-0 break-words font-semibold">{client.name}</h2></div>
    <p className="mt-4 text-xs text-[var(--muted-text)]">Créé le {new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" }).format(new Date(client.created_at))}</p>
    <div className="mt-5 flex flex-wrap items-center gap-2">
      <Link className="soft-focus inline-flex min-h-11 items-center rounded-lg px-3 text-sm font-semibold text-[var(--brand-hover)]" href={`/invoices?client=${client.id}`}>Voir les factures</Link>
      {canManage && <><SoftButton variant="secondary" onClick={() => { setName(client.name); rename.reset(); setEditing(true); }} title="Renommer le dossier" aria-label={`Renommer ${client.name}`} className="size-11 gap-2 px-0 text-sm"><Pencil size={16} aria-hidden="true" /></SoftButton><SoftButton variant="secondary" onClick={() => { remove.reset(); setDeleting(true); }} title="Supprimer le dossier" aria-label={`Supprimer ${client.name}`} className="size-11 gap-2 px-0 text-sm text-[var(--error)]"><Trash2 size={16} aria-hidden="true" /></SoftButton></>}
    </div>
    <Dialog open={editing} onOpenChange={(open) => { if (!rename.isPending) setEditing(open); }}>
      <DialogContent className="soft-card p-6"><DialogTitle>Renommer le dossier</DialogTitle><DialogDescription>Les factures restent associées au même dossier.</DialogDescription>
        <form onSubmit={(event) => { event.preventDefault(); rename.mutate({ id: client.id, name: name.trim() }, { onSuccess: () => setEditing(false) }); }} className="space-y-4">
          <label htmlFor={`rename-${client.id}`} className="block text-sm font-medium">Nom du client</label><SoftInput id={`rename-${client.id}`} required minLength={2} maxLength={150} value={name} disabled={rename.isPending} onChange={(event) => setName(event.target.value)} />
          {rename.error && <p role="alert" className="text-sm text-[var(--error)]">{rename.error.message}</p>}
          <div className="flex flex-wrap gap-3"><SoftButton type="submit" disabled={rename.isPending || name.trim().length < 2}>{rename.isPending ? "Enregistrement…" : "Enregistrer"}</SoftButton><SoftButton variant="secondary" type="button" disabled={rename.isPending} onClick={() => setEditing(false)}>Annuler</SoftButton></div>
        </form>
      </DialogContent>
    </Dialog>
    <Dialog open={deleting} onOpenChange={(open) => { if (!remove.isPending) setDeleting(open); }}>
      <DialogContent className="soft-card p-6"><DialogTitle>Supprimer ce dossier ?</DialogTitle><DialogDescription>Le dossier « {client.name} » sera supprimé s’il est vide. Un dossier contenant des factures est conservé.</DialogDescription>
        {remove.error && <p role="alert" className="text-sm text-[var(--error)]">{remove.error.message}</p>}
        <div className="flex flex-wrap gap-3"><SoftButton variant="secondary" onClick={() => setDeleting(false)} disabled={remove.isPending}>Annuler</SoftButton><SoftButton onClick={() => remove.mutate(client.id, { onSuccess: () => setDeleting(false) })} disabled={remove.isPending}>{remove.isPending ? "Suppression…" : "Confirmer la suppression"}</SoftButton></div>
      </DialogContent>
    </Dialog>
  </SoftCard>;
}
