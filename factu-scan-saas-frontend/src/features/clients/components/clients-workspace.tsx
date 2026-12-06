"use client";

import { FolderOpen } from "lucide-react";
import { useState } from "react";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { useClients } from "../hooks/use-clients";
import { ClientForm } from "./client-form";
import { ClientCard } from "./client-card";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { fadeUp, motionTiming } from "@/lib/motion";

export function ClientsWorkspace() {
  const { organization } = useOrganization();
  const clients = useClients(organization.id);
  const [tab, setTab] = useState("folders");
  const [search, setSearch] = useState("");
  const reduce = useReducedMotion();
  const folders = clients.data?.filter(client => client.name.toLocaleLowerCase("fr").includes(search.toLocaleLowerCase("fr")));
  return <>
    <h1 className="font-heading text-3xl font-bold">Dossiers clients</h1>
    <p className="mt-3 mb-8 text-[var(--muted-text)]">Regroupez les factures de chaque client de votre cabinet.</p>
    <SoftTabs value={tab} onValueChange={value => setTab(String(value))} className="min-w-0 gap-4">
      <SoftTabsList aria-label="Dossiers clients"><SoftTabsTrigger value="folders">Mes dossiers</SoftTabsTrigger>{organization.role !== "member" && <SoftTabsTrigger value="create">Nouveau dossier</SoftTabsTrigger>}</SoftTabsList>
      <SoftTabsContent value="folders"><div className="mb-5 flex flex-wrap items-end justify-between gap-3"><div className="w-full max-w-sm"><label htmlFor="folder-search" className="mb-2 block text-xs font-medium">Rechercher un dossier</label><SoftInput id="folder-search" placeholder="Nom du client" value={search} onChange={event => setSearch(event.target.value)} /></div>{clients.data && <p className="pb-3 text-xs text-[var(--muted-text)]">{folders?.length} dossier(s)</p>}</div><div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
        {clients.isPending && <p role="status">Chargement des dossiers…</p>}
        {clients.error && <p role="alert">{clients.error.message}</p>}
        {clients.data?.length === 0 && <SoftCard className="md:col-span-2"><FolderOpen className="mb-4 text-[var(--brand-hover)]" /><h2 className="text-lg font-semibold">Votre premier dossier client</h2><p className="mt-2 text-sm text-[var(--muted-text)]">Créez un dossier pour y déposer vos premières factures.</p>{organization.role !== "member" && <SoftButton className="mt-5 text-sm" onClick={() => setTab("create")}>Créer un dossier</SoftButton>}</SoftCard>}
        {clients.data && clients.data.length > 0 && folders?.length === 0 && <SoftCard className="md:col-span-2"><p role="status" className="text-sm text-[var(--muted-text)]">Aucun dossier ne correspond à votre recherche.</p></SoftCard>}
        <AnimatePresence initial={false}>{folders?.map((client, index) => <motion.div key={client.id} layout={reduce ? false : "position"} variants={fadeUp} initial={reduce ? false : "hidden"} animate="visible" exit={reduce ? undefined : "exit"} transition={{ delay: Math.min(index, 5) * motionTiming.stagger }} className="min-w-0"><ClientCard client={client} canManage={organization.role !== "member"} /></motion.div>)}</AnimatePresence>
      </div></SoftTabsContent>
      {organization.role !== "member" && <SoftTabsContent value="create" keepMounted><SoftCard className="max-w-xl"><h2 className="font-heading mb-5 text-lg font-bold">Nouveau dossier</h2><ClientForm organizationId={organization.id} onCreated={() => setTab("folders")} /><p className="mt-5 text-xs leading-relaxed text-[var(--muted-text)]">{organization.plan === "free" ? "Le plan Gratuit comprend un dossier client." : "Le plan Pro permet plusieurs dossiers clients."}</p></SoftCard></SoftTabsContent>}
    </SoftTabs>
  </>;
}
