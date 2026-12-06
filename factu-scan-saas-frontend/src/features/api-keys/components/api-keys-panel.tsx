"use client";

import { useState } from "react";
import { apiDocumentationUrl, apiUrl } from "@/lib/api-client";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import type { ApiKeyCreated } from "@/types/api";
import { ApiKeyForm } from "./api-key-form";
import { ApiKeyList } from "./api-key-list";
import { ApiKeySecret } from "./api-key-secret";

export function ApiKeysPanel({ org }: { org: string }) {
  const [tab, setTab] = useState("keys");
  const [created, setCreated] = useState<ApiKeyCreated | null>(null);
  return <><p className="mb-4 text-sm leading-relaxed text-[var(--muted-text)]">Connectez vos outils au cabinet. Les clés conservent les quotas et les droits d’accès de cette organisation.</p>
    <SoftTabs value={tab} onValueChange={value => setTab(String(value))}><SoftTabsList aria-label="Clés API"><SoftTabsTrigger value="keys">Mes clés</SoftTabsTrigger><SoftTabsTrigger value="create">Nouvelle clé</SoftTabsTrigger><SoftTabsTrigger value="guide">Utilisation</SoftTabsTrigger></SoftTabsList>
      <SoftTabsContent value="keys"><ApiKeyList org={org} /></SoftTabsContent>
      <SoftTabsContent value="create" keepMounted><ApiKeyForm org={org} onCreated={key => { setCreated(key); setTab("keys"); }} /></SoftTabsContent>
      <SoftTabsContent value="guide"><SoftCard><h3 className="font-heading text-lg font-bold">Utiliser une clé API</h3><p className="mt-3 text-sm leading-relaxed">Ajoutez l’en-tête Authorization à votre intégration. Les autorisations s’activent séparément ; lire une facture ne permet pas d’en déposer une. L’export exige toujours le plan Pro.</p><pre className="soft-input mt-5 overflow-x-auto rounded-xl p-4 text-xs leading-relaxed">{`GET ${apiUrl("/invoices")}?organization_id=${org}\nAuthorization: Bearer VOTRE_CLE_API`}</pre><p className="mt-4 text-xs leading-relaxed text-[var(--muted-text)]">Le secret reste dans votre outil d’intégration. Les corrections, confirmations, validations, membres et clés se gèrent dans votre session FactuScan. Une perte des droits de gestion du créateur révoque ses clés.</p><a href={apiDocumentationUrl()} target="_blank" rel="noreferrer" className="soft-focus mt-4 inline-flex min-h-11 items-center rounded-lg text-sm font-semibold text-[var(--brand-hover)]">Ouvrir la documentation API</a></SoftCard></SoftTabsContent>
    </SoftTabs>
    {created && <ApiKeySecret created={created} onClose={() => setCreated(null)} />}
  </>;
}
