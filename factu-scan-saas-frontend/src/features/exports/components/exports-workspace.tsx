"use client";

import { useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useClients } from "@/features/clients/hooks/use-clients";
import { useExportDownload, useExportPreview } from "../hooks/use-exports";
import { usePlans } from "@/features/subscriptions/components/plans-provider";

export function ExportsWorkspace() {
  const { organization } = useOrganization();
  const { showPlans } = usePlans();
  const [filters, setFilters] = useState({ client: "", from: "", to: "" });
  const clients = useClients(organization.id);
  const preview = useExportPreview(organization.id, filters);
  const download = useExportDownload(organization.id, filters);
  const free = organization.plan === "free";
  const disabled = download.isPending || (!free && (!preview.data?.can_export || !preview.data.eligible_count || preview.isFetching || !!preview.error));
  const requestDownload = (format: "xlsx" | "csv") => {
    if (free) showPlans("Les exports Excel et CSV sont inclus dans le plan Pro.");
    else download.mutate(format);
  };
  return <><h1 className="font-heading text-3xl font-bold">Exports Excel et CSV</h1><p className="mt-3 mb-8 text-[var(--muted-text)]">Retrouvez vos factures vérifiées dans un classeur Excel ou un fichier CSV.</p>
    <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_340px]"><SoftCard className="min-w-0 self-start"><h2 className="font-heading text-lg font-bold">Sélectionner les factures</h2>
      <div className="mt-6 grid gap-5 sm:grid-cols-2"><div className="sm:col-span-2"><label htmlFor="export-client" className="mb-2 block text-sm">Dossier client</label><select id="export-client" className="soft-focus soft-input min-h-12 w-full rounded-2xl bg-[var(--surface)] px-4 text-sm" value={filters.client} onChange={event => setFilters({ ...filters, client: event.target.value })}><option value="">Tous les dossiers</option>{clients.data?.map(folder => <option key={folder.id} value={folder.id}>{folder.name}</option>)}</select></div>
        <div><label htmlFor="export-from" className="mb-2 block text-sm">Dépôt à partir du</label><SoftInput id="export-from" type="date" value={filters.from} onChange={event => setFilters({ ...filters, from: event.target.value })} /></div><div><label htmlFor="export-to" className="mb-2 block text-sm">Dépôt jusqu’au</label><SoftInput id="export-to" type="date" value={filters.to} onChange={event => setFilters({ ...filters, to: event.target.value })} /></div>
      </div><p className="mt-3 text-xs text-[var(--muted-text)]">Dates de dépôt inclusives, en UTC. Sans dates : tous les dépôts.</p>
      {clients.error && <p role="alert" className="mt-4 text-sm">{clients.error.message}</p>}
      {preview.isPending && <p role="status" className="mt-6">Préparation de la sélection…</p>}
      {preview.error && <p role="alert" className="mt-6 text-sm text-[var(--error)]">{preview.error.message}</p>}
      {preview.data && <div className="mt-6"><p className="font-heading text-xl font-bold">{preview.data.eligible_count} facture(s) exportable(s)</p><p className="mt-2 text-sm text-[var(--muted-text)]">{preview.data.excluded_count} document(s) exclu(s), sans validation courante.</p>{!preview.data.can_export && <p className="mt-4 text-sm">Les exports Excel et CSV sont inclus dans le plan Pro.</p>}</div>}
      <div className="mt-6 flex flex-wrap gap-4"><SoftButton className="gap-2" disabled={disabled} onClick={() => requestDownload("xlsx")}><FileSpreadsheet size={18} />{download.isPending && download.variables === "xlsx" ? "Préparation Excel…" : "Télécharger Excel (.xlsx)"}</SoftButton><SoftButton variant="secondary" className="gap-2" disabled={disabled} onClick={() => requestDownload("csv")}><Download size={18} />{download.isPending && download.variables === "csv" ? "Préparation CSV…" : "Télécharger le CSV"}</SoftButton></div>
      {download.error && <p role="alert" className="mt-4 text-sm text-[var(--error)]">{download.error.message}</p>}
    </SoftCard><SoftCard className="self-start"><h2 className="font-heading text-lg font-bold">Un classeur prêt à ouvrir</h2><p className="mt-4 text-sm leading-relaxed text-[var(--muted-text)]">Excel contient les onglets Factures et TVA, avec des en-têtes en français et des filtres. Les montants et dates sont reconnus par Excel ; l’ICE et le numéro restent du texte pour conserver leurs zéros initiaux.</p><p className="mt-4 text-sm leading-relaxed text-[var(--muted-text)]">Seules les factures validées dans leur révision actuelle sont incluses. Une réouverture les retire des prochains exports. Aucun compte comptable n’est attribué automatiquement.</p><p className="mt-4 text-xs leading-relaxed text-[var(--muted-text)]">Le CSV reste disponible : UTF-8, séparateur point-virgule, montants avec point décimal. Pour ce format, importez les identifiants comme texte dans votre tableur. Maximum : 10 000 factures par export.</p></SoftCard></div>
  </>;
}
