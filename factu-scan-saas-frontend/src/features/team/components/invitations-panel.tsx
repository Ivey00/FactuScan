"use client";

import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useInvitationDelivery, useInvitations, useTeamCommand } from "../hooks/use-team";
import { invitationLabels, roleLabels } from "../copy";
import type { InvitationCreate, OrganizationView } from "@/types/api";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

export function InvitationsPanel({ organization }: { organization: OrganizationView }) {
  const { showPlans } = usePlans();
  const [page, setPage] = useState(1);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<InvitationCreate["role"]>("member");
  const result = useInvitations(organization.id, page, organization.role !== "member");
  const command = useTeamCommand(organization.id);
  const delivery = useInvitationDelivery(organization.id);
  const free = organization.plan === "free";
  return <div className="grid min-w-0 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
    <SoftCard><h2 className="font-heading text-lg font-bold">Inviter un collègue</h2><p className="mt-2 text-sm text-[var(--muted-text)]">Un lien personnel limité dans le temps est envoyé par e-mail.</p>
      {delivery.data?.mode === "local" && <div className="mt-4 rounded-xl border border-[var(--warning-border)]/30 p-4 text-sm leading-relaxed"><p className="font-semibold">Boîte de test locale active</p><p className="mt-2">Les messages restent sur cet ordinateur. Ils n’arrivent pas dans Gmail ni dans une boîte externe.</p><a className="soft-focus mt-2 inline-flex min-h-11 items-center rounded-lg font-semibold text-[var(--brand-hover)]" href={delivery.data.local_inbox_url ?? undefined} target="_blank" rel="noreferrer">Ouvrir la boîte de test</a></div>}
      {delivery.data?.mode === "smtp" && <p className="mt-4 text-xs leading-relaxed text-[var(--muted-text)]">Envoi par le serveur e-mail configuré. Une acceptation par ce serveur ne garantit pas l’arrivée en boîte de réception ; vérifiez aussi les indésirables.</p>}
      {delivery.data?.mode === "https" && <p className="mt-4 text-xs leading-relaxed text-[var(--muted-text)]">Envoi par le fournisseur e-mail HTTPS configuré. Vérifiez également les indésirables du destinataire.</p>}
      {delivery.data?.mode === "disabled" && <p className="mt-4 rounded-xl border border-border p-4 text-sm text-[var(--muted-text)]">L’envoi d’invitations est désactivé sur ce déploiement. Configurez un fournisseur e-mail HTTPS pour inviter vos collaborateurs.</p>}
      {delivery.error && <p role="alert" className="mt-4 text-sm text-[var(--error)]">{delivery.error.message}</p>}
      {command.isSuccess && command.variables && ("invite" in command.variables || ("action" in command.variables && command.variables.action === "resend")) && <p role="status" className="mt-4 text-sm text-[var(--success)]">{delivery.data?.mode === "local" ? "Invitation disponible dans la boîte de test locale et dans les invitations reçues du compte destinataire." : "Invitation transmise au serveur e-mail et disponible dans les invitations reçues du compte destinataire."}</p>}
      {free && <div className="mt-4"><p className="text-sm text-[var(--warning)]">Le plan Gratuit comprend un utilisateur. Le plan Pro est nécessaire pour inviter des collègues.</p><SoftButton className="mt-3 text-sm" onClick={() => showPlans("Invitez vos collègues avec le plan Pro.")}>Débloquer les invitations</SoftButton></div>}
      <form className="mt-5 space-y-4" onSubmit={event => { event.preventDefault(); command.mutate({ invite: { email: email.trim(), role } }, { onSuccess: () => { setEmail(""); setPage(1); } }); }}><fieldset className="space-y-4" disabled={free || command.isPending || delivery.data?.mode === "disabled"}>
        <div><label htmlFor="invite-email" className="mb-2 block text-sm">Adresse e-mail du collègue</label><SoftInput id="invite-email" type="email" required maxLength={254} autoComplete="off" value={email} onChange={event => setEmail(event.target.value)} /></div>
        <div><label htmlFor="invite-role" className="mb-2 block text-sm">Rôle</label><select id="invite-role" className="soft-input soft-focus min-h-12 w-full rounded-2xl bg-[var(--surface)] px-4 text-sm" value={role} onChange={event => setRole(event.target.value as InvitationCreate["role"])}><option value="member">Membre</option>{organization.role === "owner" && <option value="admin">Administrateur</option>}</select></div>
        <SoftButton type="submit" disabled={free || command.isPending}>{command.isPending ? "Envoi…" : "Envoyer l’invitation"}</SoftButton>
      </fieldset></form>
      {command.error && <p role="alert" className="mt-4 text-sm text-[var(--error)]">{command.error.message}</p>}
    </SoftCard>
    <SoftCard className="min-w-0"><h2 className="font-heading mb-4 text-lg font-bold">Invitations envoyées</h2>
      {result.isPending && <p role="status">Chargement des invitations…</p>}{result.error && <><p role="alert" className="text-sm">{result.error.message}</p><SoftButton className="mt-4" onClick={() => result.refetch()}>Réessayer</SoftButton></>}
      {result.data && <><ul className="divide-y divide-[var(--text)]/10">{result.data.items.map(invitation => {
        const canManage = organization.role === "owner" || invitation.role === "member";
        return <li key={invitation.id} className="py-4 first:pt-0"><p className="text-sm font-semibold break-all">{invitation.email}</p><p className="mt-2 text-xs text-[var(--muted-text)]">{roleLabels[invitation.role]} · {invitationLabels[invitation.status]} · Expiration : {new Date(invitation.expires_at).toLocaleString("fr-FR")}</p>
          {invitation.status !== "accepted" && canManage && <div className="mt-3 flex flex-wrap gap-3"><SoftButton variant="secondary" className="text-xs" disabled={free || command.isPending} onClick={() => command.mutate({ id: invitation.id, action: "resend" })}>Renvoyer</SoftButton>{invitation.status !== "revoked" && <SoftButton variant="secondary" className="text-xs" disabled={command.isPending} onClick={() => command.mutate({ id: invitation.id, action: "revoke" })}>Révoquer</SoftButton>}</div>}
        </li>;
      })}</ul>{!result.data.total && <p className="text-sm text-[var(--muted-text)]">Aucune invitation envoyée.</p>}
        {result.data.total > result.data.page_size && <div className="mt-4 flex items-center justify-between gap-3 text-xs"><SoftButton variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span>Page {page}</span><SoftButton variant="secondary" disabled={page * result.data.page_size >= result.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div>}
      </>}
    </SoftCard>
  </div>;
}
