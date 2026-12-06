"use client";

import { useOrganization } from "@/components/layout/app-shell";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import { useTeam } from "../hooks/use-team";
import { MembersList } from "./members-list";
import { InvitationsPanel } from "./invitations-panel";
import { ReceivedInvitations } from "./received-invitations";
import { ApiKeysPanel } from "@/features/api-keys/components/api-keys-panel";

export function TeamWorkspace() {
  const { organization } = useOrganization();
  const result = useTeam(organization.id);
  const manage = organization.role !== "member";
  return <><h1 className="font-heading text-3xl font-bold">Équipe</h1><p className="mt-3 mb-6 text-[var(--muted-text)]">Les collaborateurs de {organization.name} et leurs accès.</p>
    <SoftTabs defaultValue="members"><SoftTabsList aria-label="Gestion de l’équipe"><SoftTabsTrigger value="members">Membres</SoftTabsTrigger>{manage && <SoftTabsTrigger value="invitations">Invitations</SoftTabsTrigger>}<SoftTabsTrigger value="received">Invitations reçues</SoftTabsTrigger>{manage && <SoftTabsTrigger value="api-keys">Clés API</SoftTabsTrigger>}</SoftTabsList>
      <SoftTabsContent value="members"><SoftCard className="min-w-0"><h2 className="font-heading text-lg font-bold">Membres de l’organisation</h2><p className="mt-2 mb-5 text-xs text-[var(--muted-text)]">{result.data ? `${result.data.members.length} utilisateur(s)${result.data.member_limit ? " / " + result.data.member_limit : " · Plan Pro"}` : "Chargement…"}. Le propriétaire gère les administrateurs ; les administrateurs gèrent les membres.</p>
        {result.isPending && <p role="status">Chargement de l’équipe…</p>}{result.error && <><p role="alert">{result.error.message}</p><SoftButton className="mt-4" onClick={() => result.refetch()}>Réessayer</SoftButton></>}{result.data && <MembersList organization={organization} members={result.data.members} />}
      </SoftCard></SoftTabsContent>
      {manage && <SoftTabsContent value="invitations" keepMounted><InvitationsPanel organization={organization} /></SoftTabsContent>}
      <SoftTabsContent value="received"><ReceivedInvitations /></SoftTabsContent>
      {manage && <SoftTabsContent value="api-keys" keepMounted><ApiKeysPanel org={organization.id} /></SoftTabsContent>}
    </SoftTabs>
  </>;
}
