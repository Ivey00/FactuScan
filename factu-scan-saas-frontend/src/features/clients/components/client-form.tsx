"use client";

import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useCreateClient } from "../hooks/use-clients";

export function ClientForm({ organizationId, onCreated }: { organizationId: string; onCreated?: () => void }) {
  const [name, setName] = useState("");
  const create = useCreateClient(organizationId);
  return <form onSubmit={(event) => { event.preventDefault(); create.mutate(name.trim(), { onSuccess: () => { setName(""); onCreated?.(); } }); }} className="space-y-4">
    <label htmlFor="client-name" className="block text-sm font-medium">Nom du client</label>
    <SoftInput id="client-name" required minLength={2} maxLength={150} value={name} onChange={(event) => setName(event.target.value)} disabled={create.isPending} />
    {create.error && <p role="alert" className="text-sm text-[var(--error)]">{create.error.message}</p>}
    <SoftButton type="submit" disabled={create.isPending || name.trim().length < 2}>{create.isPending ? "Création…" : "Créer le dossier"}</SoftButton>
  </form>;
}
