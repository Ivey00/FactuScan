"use client";

import { useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { useApiKeys, useRevokeApiKey } from "../hooks/use-api-keys";
import { keyStatus, scopeLabels } from "../copy";
import type { ApiKeyView } from "@/types/api";

export function ApiKeyList({ org }: { org: string }) {
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<ApiKeyView | null>(null);
  const result = useApiKeys(org, page);
  const revoke = useRevokeApiKey(org);
  return <SoftCard className="min-w-0"><div className="flex flex-wrap items-center justify-between gap-4"><h3 className="font-heading text-lg font-bold">Clés de l’organisation</h3><SoftButton variant="secondary" className="text-xs" disabled={result.isFetching} onClick={() => result.refetch()}>Actualiser les clés</SoftButton></div>
    {result.isPending && <p role="status" className="mt-5">Chargement des clés…</p>}{result.error && <p role="alert" className="mt-5 text-sm text-[var(--error)]">{result.error.message}</p>}
    {result.data && <>{!result.data.total && <p className="mt-6 text-sm text-[var(--muted-text)]">Aucune clé API créée. Ajoutez une clé depuis l’onglet Nouvelle clé.</p>}<ul className="mt-4 divide-y divide-[var(--text)]/10">{result.data.items.map(key => <li key={key.id} className="py-5"><div className="flex flex-wrap items-start justify-between gap-4"><div className="min-w-0"><p className="text-sm font-semibold break-words">{key.name} <span className="ml-2 text-xs font-normal">· {keyStatus[key.status]}</span></p><p className="mt-2 font-mono text-xs">{key.prefix}…</p><p className="mt-2 text-xs text-[var(--muted-text)]">Créée par {key.creator_name} · Expire le {new Date(key.expires_at).toLocaleDateString("fr-FR")}</p></div>{key.status === "active" && <SoftButton variant="secondary" className="text-xs text-[var(--error)]" onClick={() => { revoke.reset(); setSelected(key); }}>Révoquer la clé</SoftButton>}</div>
      <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-2">{key.scopes.map(scope => <li key={scope} className="text-xs text-[var(--muted-text)]">{scopeLabels[scope]}</li>)}</ul><p className="mt-3 text-xs">{key.use_count} requête(s) authentifiée(s) · Dernière utilisation : {key.last_used_at ? new Date(key.last_used_at).toLocaleString("fr-FR") : "Jamais"}</p>
    </li>)}</ul>{result.data.total > result.data.page_size && <div className="mt-4 flex items-center justify-between gap-3 text-xs"><SoftButton variant="secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Précédent</SoftButton><span>Page {page}</span><SoftButton variant="secondary" disabled={page * result.data.page_size >= result.data.total} onClick={() => setPage(page + 1)}>Suivant</SoftButton></div>}</>}
    <Dialog open={!!selected} onOpenChange={open => { if (!open && !revoke.isPending) setSelected(null); }}><DialogContent className="soft-card p-6"><DialogTitle>Révoquer cette clé API ?</DialogTitle><DialogDescription>La clé « {selected?.name} » ne pourra plus authentifier de nouvelles requêtes. Vous pourrez créer une nouvelle clé pour reprendre l’intégration.</DialogDescription>{revoke.error && <p role="alert" className="text-sm text-[var(--error)]">{revoke.error.message}</p>}<div className="flex flex-wrap gap-3"><SoftButton variant="secondary" disabled={revoke.isPending} onClick={() => setSelected(null)}>Annuler</SoftButton><SoftButton disabled={revoke.isPending} onClick={() => { if (selected) revoke.mutate(selected.id, { onSuccess: () => setSelected(null) }); }}>Confirmer la révocation</SoftButton></div></DialogContent></Dialog>
  </SoftCard>;
}
