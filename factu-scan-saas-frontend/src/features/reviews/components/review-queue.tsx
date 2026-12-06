"use client";

import { useState } from "react";
import { useOrganization } from "@/components/layout/app-shell";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { useClients } from "@/features/clients/hooks/use-clients";
import { InvoiceTable } from "@/features/invoices/components/invoice-table";
import { useReviewQueue } from "../hooks/use-review";

export function ReviewQueue() {
  const { organization } = useOrganization();
  const [page, setPage] = useState(1);
  const [client, setClient] = useState("");
  const queue = useReviewQueue(organization.id, page, client);
  const clients = useClients(organization.id);
  return <><h1 className="font-heading text-3xl font-bold">À vérifier</h1><p className="mt-3 mb-8 text-[var(--muted-text)]">Toutes les factures lues attendent votre vérification, même sans anomalie détectée. Les plus anciennes apparaissent en premier.</p>
    <SoftCard className="min-w-0"><label htmlFor="review-client" className="mb-2 block text-sm font-medium">Dossier client</label><select id="review-client" value={client} onChange={event => { setClient(event.target.value); setPage(1); }} className="soft-focus soft-input min-h-12 w-full max-w-md rounded-2xl bg-[var(--surface)] px-4 text-sm"><option value="">Tous les dossiers</option>{clients.data?.map(folder => <option key={folder.id} value={folder.id}>{folder.name}</option>)}</select>
      {clients.error && <p role="alert" className="mt-4 text-sm">{clients.error.message}</p>}
      {queue.isPending && <p role="status" className="py-8">Chargement des documents à vérifier…</p>}
      {queue.error && <div className="py-6"><p role="alert">{queue.error.message}</p><SoftButton className="mt-4" onClick={() => queue.refetch()}>Réessayer</SoftButton></div>}
      {queue.data && <><InvoiceTable invoices={queue.data.items} /><div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[var(--text)]/10 pt-5 text-xs"><span>{queue.data.total} facture(s) à vérifier</span><div className="flex items-center gap-3"><SoftButton variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span>Page {page}</span><SoftButton variant="secondary" disabled={page * queue.data.page_size >= queue.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div></div></>}
    </SoftCard></>;
}
