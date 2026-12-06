"use client";

import Link from "next/link";
import { Bell } from "lucide-react";
import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import type { ReceivedInvitation } from "@/types/api";
import { roleLabels } from "../copy";
import { useAcceptReceivedInvitation, useReceivedInvitations } from "../hooks/use-received-invitations";

export function InvitationNotification() {
  const invitations = useReceivedInvitations();
  const count = invitations.data?.total ?? 0;
  return <Link href="/received-invites" aria-label={`Invitations reçues${count ? " : " + count : ""}`} title="Invitations reçues" className="soft-button soft-focus relative flex size-11 shrink-0 items-center justify-center rounded-2xl text-[var(--brand-hover)]"><Bell size={19} aria-hidden="true" />{!!count && <span aria-hidden="true" className="absolute -top-1 -right-1 flex min-h-5 min-w-5 items-center justify-center rounded-full bg-[var(--brand-button)] px-1 text-[10px] font-bold text-white">{count > 9 ? "9+" : count}</span>}</Link>;
}

export function ReceivedInvitations() {
  const [page, setPage] = useState(1);
  const result = useReceivedInvitations(page);
  const accept = useAcceptReceivedInvitation();
  const [selected, setSelected] = useState<ReceivedInvitation | null>(null);
  const [link, setLink] = useState("");
  return <SoftCard className="min-w-0"><div className="flex flex-wrap items-center justify-between gap-4"><h2 className="font-heading text-lg font-bold">Invitations reçues</h2><SoftButton variant="secondary" className="text-xs" disabled={result.isFetching} onClick={() => result.refetch()}>Actualiser</SoftButton></div><p className="mt-3 text-sm leading-relaxed text-[var(--muted-text)]">Les invitations envoyées à l’adresse de votre compte apparaissent ici, quel que soit votre plan actuel. Rejoindre un cabinet conserve votre espace personnel.</p>
    {result.isPending && <p role="status" className="mt-5">Chargement des invitations…</p>}{result.error && <p role="alert" className="mt-5 text-sm text-[var(--error)]">{result.error.message}</p>}{accept.error && <p role="alert" className="mt-5 text-sm text-[var(--error)]">{accept.error.message}</p>}
    {result.data && <>{!result.data.total && <p className="mt-6 text-sm">Aucune invitation en attente.</p>}<ul className="mt-5 divide-y divide-[var(--text)]/10">{result.data.items.map(invitation => <li key={invitation.id} className="flex flex-wrap items-center justify-between gap-4 py-4"><div className="min-w-0"><p className="text-sm font-semibold break-words">{invitation.organization_name}</p><p className="mt-2 text-xs text-[var(--muted-text)]">{roleLabels[invitation.role]} · Expire le {new Date(invitation.expires_at).toLocaleString("fr-FR")}</p></div><SoftButton className="text-sm" disabled={accept.isPending} onClick={() => { accept.reset(); setLink(""); setSelected(invitation); }}>Rejoindre</SoftButton></li>)}</ul>{result.data.total > result.data.page_size && <div className="mt-5 flex items-center justify-between gap-3 text-xs"><SoftButton variant="secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span>Page {page}</span><SoftButton variant="secondary" disabled={page * result.data.page_size >= result.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div>}</>}
    <Dialog open={!!selected} onOpenChange={open => { if (!open && !accept.isPending) setSelected(null); }}><DialogContent className="soft-card p-6"><DialogTitle>Rejoindre {selected?.organization_name}</DialogTitle><DialogDescription>Ouvrez directement le lien reçu dans votre e-mail, ou collez-le ici pour confirmer votre invitation. En mode test local, il se trouve dans la boîte de test.</DialogDescription><form className="space-y-4" onSubmit={event => { event.preventDefault(); if (selected) accept.mutate({ invitation: selected, link }); }}><div><label htmlFor="received-invitation-link" className="mb-2 block text-sm">Lien reçu par e-mail</label><SoftInput id="received-invitation-link" type="password" autoComplete="off" required value={link} onChange={event => setLink(event.target.value)} /></div>{accept.error && <p role="alert" className="text-sm text-[var(--error)]">{accept.error.message}</p>}<div className="flex flex-wrap gap-3"><SoftButton variant="secondary" type="button" disabled={accept.isPending} onClick={() => setSelected(null)}>Annuler</SoftButton><SoftButton type="submit" disabled={accept.isPending || !link.trim()}>Confirmer l’invitation</SoftButton></div></form></DialogContent></Dialog>
  </SoftCard>;
}
