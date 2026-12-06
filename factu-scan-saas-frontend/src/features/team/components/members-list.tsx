"use client";

import { useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { useTeamCommand } from "../hooks/use-team";
import { roleLabels } from "../copy";
import type { MemberView, OrganizationView } from "@/types/api";

export function MembersList({ organization, members }: { organization: OrganizationView; members: MemberView[] }) {
  const command = useTeamCommand(organization.id);
  const [change, setChange] = useState<{ member: MemberView; role?: "admin" | "member" } | null>(null);
  function actions(member: MemberView) {
    const canManage = member.role !== "owner" && (organization.role === "owner" || (organization.role === "admin" && member.role === "member"));
    return canManage && <div className="flex flex-wrap gap-3 md:justify-end">
        {organization.role === "owner" && <SoftButton variant="secondary" className="text-xs" onClick={() => { command.reset(); setChange({ member, role: member.role === "admin" ? "member" : "admin" }); }}>Passer {member.role === "admin" ? "membre" : "administrateur"}</SoftButton>}
        <SoftButton variant="secondary" className="text-xs text-[var(--error)]" onClick={() => { command.reset(); setChange({ member }); }}>Retirer</SoftButton>
      </div>;
  }
  return <><ul className="divide-y divide-[var(--text)]/10 md:hidden">{members.map(member => <li key={member.id} className="space-y-3 py-4"><p className="text-sm font-semibold">{member.full_name}</p><p className="text-xs break-all text-[var(--muted-text)]">{member.email}</p><p className="text-xs font-medium">{roleLabels[member.role]}</p>{actions(member)}</li>)}</ul>
    <div className="hidden max-w-full overflow-x-auto md:block"><table className="w-full min-w-[520px] text-left text-sm"><thead><tr className="border-b border-[var(--text)]/10"><th className="py-3">Collaborateur</th><th>Rôle</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>
    {members.map(member => <tr key={member.id} className="border-b border-[var(--text)]/10"><td className="py-4 pr-4"><p className="font-semibold">{member.full_name}</p><p className="mt-1 text-xs text-[var(--muted-text)]">{member.email}</p></td><td className="pr-3 text-xs">{roleLabels[member.role]}</td><td>{actions(member)}</td></tr>)}
  </tbody></table></div>
    <Dialog open={!!change} onOpenChange={open => { if (!open && !command.isPending) setChange(null); }}><DialogContent className="soft-card p-6"><DialogTitle>{change?.role ? "Modifier le rôle ?" : "Retirer ce membre ?"}</DialogTitle><DialogDescription>{change?.member.full_name} · {change?.member.email}. {change?.role ? `Son nouveau rôle sera : ${roleLabels[change.role]}.` : "Cette personne perdra l’accès à cette organisation. Ses documents et son historique seront conservés."}</DialogDescription>
      {command.error && <p role="alert" className="text-sm text-[var(--error)]">{command.error.message}</p>}
      <div className="flex flex-wrap gap-3"><SoftButton variant="secondary" disabled={command.isPending} onClick={() => setChange(null)}>Annuler</SoftButton><SoftButton disabled={command.isPending} onClick={() => { if (change) command.mutate(change.role ? { id: change.member.id, role: change.role } : { remove: change.member.id }, { onSuccess: () => setChange(null) }); }}>Confirmer</SoftButton></div>
    </DialogContent></Dialog>
  </>;
}
