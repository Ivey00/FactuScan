"use client";

import { useState } from "react";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useCreateApiKey } from "../hooks/use-api-keys";
import { scopeLabels } from "../copy";
import type { ApiKeyCreate, ApiKeyCreated } from "@/types/api";

export function ApiKeyForm({ org, onCreated }: { org: string; onCreated: (key: ApiKeyCreated) => void }) {
  const [name, setName] = useState("");
  const [scopes, setScopes] = useState<ApiKeyCreate["scopes"]>(["invoices:read"]);
  const [days, setDays] = useState(90);
  const create = useCreateApiKey(org);
  return <SoftCard className="max-w-2xl"><h3 className="font-heading text-lg font-bold">Nouvelle clé API</h3><p className="mt-3 text-sm leading-relaxed text-[var(--muted-text)]">Choisissez les accès nécessaires à votre intégration. Le secret sera affiché une seule fois.</p>
    <form className="mt-6 space-y-4" onSubmit={event => { event.preventDefault(); create.mutate({ name: name.trim(), scopes, expires_in_days: days }, { onSuccess: value => { onCreated(value); setName(""); setScopes(["invoices:read"]); create.reset(); } }); }}><fieldset className="space-y-4" disabled={create.isPending}>
      <div><label htmlFor="api-key-name" className="mb-2 block text-sm">Nom de l’intégration</label><SoftInput id="api-key-name" required maxLength={100} value={name} onChange={event => setName(event.target.value)} placeholder="Ex. Connecteur comptable" /></div>
      <div><label htmlFor="api-key-days" className="mb-2 block text-sm">Validité</label><select id="api-key-days" className="soft-input soft-focus min-h-12 w-full rounded-2xl bg-[var(--surface)] px-4 text-sm" value={days} onChange={event => setDays(Number(event.target.value))}>{[1, 7, 30, 90, 365].map(value => <option key={value} value={value}>{value} jour{value > 1 ? "s" : ""}</option>)}</select></div>
      <fieldset><legend className="mb-2 text-sm font-medium">Autorisations</legend>{Object.entries(scopeLabels).map(([scope, label]) => <label key={scope} className="flex min-h-11 cursor-pointer items-center gap-3 text-sm"><input type="checkbox" className="size-5 shrink-0 accent-[var(--brand-hover)]" value={scope} checked={scopes.includes(scope as ApiKeyCreate["scopes"][number])} onChange={event => setScopes(event.target.checked ? [...scopes, scope as ApiKeyCreate["scopes"][number]] : scopes.filter(item => item !== scope))} />{label}</label>)}</fieldset>
      <p className="text-xs leading-relaxed text-[var(--muted-text)]">Pour déposer puis consulter les résultats, activez Déposer et Lire les factures. Consulter les dossiers permet de retrouver leur identifiant.</p>
      {create.error && <p role="alert" className="text-sm text-[var(--error)]">{create.error.message}</p>}
      <SoftButton type="submit" disabled={create.isPending || !name.trim() || !scopes.length}>{create.isPending ? "Création…" : "Créer la clé"}</SoftButton>
    </fieldset></form>
  </SoftCard>;
}
