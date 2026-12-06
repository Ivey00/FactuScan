"use client";

import Link from "next/link";
import { Users } from "lucide-react";
import { useTeam } from "@/features/team/hooks/use-team";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { Skeleton } from "@/components/ui/skeleton";

// Only mounted by DashboardHome for owner/admin. Members never issue this query here.
export function DashboardMembers({ organizationId }: { organizationId: string }) {
  const team = useTeam(organizationId);
  const labels = { owner: "Propriétaire", admin: "Administrateur", member: "Membre" };
  return <SoftCard className="col-span-12 xl:col-span-4"><div className="mb-4 flex items-center gap-3"><span className="icon-tile"><Users size={20} aria-hidden="true" /></span><div><h2 className="font-heading text-base font-semibold">Membres de l’organisation</h2><p className="mt-1 text-xs text-[var(--muted-text)]">Visible aux propriétaires et administrateurs</p></div></div>
    {team.isPending && <div role="status"><span className="sr-only">Chargement des membres</span><Skeleton className="h-28 w-full" /></div>}
    {team.error && <div><p role="alert" className="text-sm text-[var(--error)]">{team.error.message}</p><SoftButton variant="secondary" className="mt-3" onClick={() => team.refetch()}>Réessayer</SoftButton></div>}
    {team.data && <><p className="mb-4 text-sm text-[var(--muted-text)]"><strong className="mr-2 text-3xl font-semibold text-[var(--text)]">{team.data.members.length}</strong>collaborateur(s)</p><ul className="divide-y divide-border">{team.data.members.slice(0, 5).map(member => <li key={member.id} className="flex min-w-0 items-center justify-between gap-3 py-3"><span className="min-w-0 truncate text-sm font-medium">{member.full_name}</span><span className="shrink-0 text-xs text-[var(--muted-text)]">{labels[member.role]}</span></li>)}</ul></>}
    <Link href="/team" className="soft-focus mt-3 inline-flex min-h-11 items-center rounded-lg text-sm font-semibold text-[var(--brand-hover)]">Gérer l’équipe</Link>
  </SoftCard>;
}
