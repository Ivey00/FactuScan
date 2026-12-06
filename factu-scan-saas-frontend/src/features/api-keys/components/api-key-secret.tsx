"use client";

import { useState } from "react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftInput } from "@/components/ui/soft/soft-input";
import type { ApiKeyCreated } from "@/types/api";

export function ApiKeySecret({ created, onClose }: { created: ApiKeyCreated; onClose: () => void }) {
  const [visible, setVisible] = useState(false);
  const [copy, setCopy] = useState("");
  return <Dialog open onOpenChange={open => { if (!open) onClose(); }}><DialogContent className="soft-card p-6"><DialogTitle>Votre clé API est prête</DialogTitle><DialogDescription>Enregistrez le secret de « {created.key.name} » maintenant. Après fermeture, vous pourrez consulter ses informations et la révoquer, mais son secret ne sera plus affiché.</DialogDescription>
    <div><label htmlFor="api-key-secret" className="mb-2 block text-sm">Secret de la clé API</label><SoftInput id="api-key-secret" type={visible ? "text" : "password"} autoComplete="off" readOnly value={created.secret} onFocus={event => event.target.select()} /></div>
    <div className="flex flex-wrap gap-3"><SoftButton variant="secondary" onClick={() => setVisible(!visible)}>{visible ? "Masquer" : "Afficher"}</SoftButton><SoftButton variant="secondary" onClick={async () => { try { await navigator.clipboard.writeText(created.secret); setCopy("Clé copiée."); } catch { setCopy("Copie indisponible : sélectionnez et copiez le champ manuellement."); } }}>Copier la clé</SoftButton></div>
    {copy && <p role="status" className="text-xs">{copy}</p>}
    <SoftButton onClick={onClose}>J’ai enregistré ma clé</SoftButton>
  </DialogContent></Dialog>;
}
