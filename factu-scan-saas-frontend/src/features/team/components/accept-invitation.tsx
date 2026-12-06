"use client";

import Link from "next/link";
import { useState } from "react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { SoftTabs, SoftTabsContent, SoftTabsList, SoftTabsTrigger } from "@/components/ui/soft/soft-tabs";
import { useSession } from "@/features/auth/hooks/use-auth";
import { useInvitation, useJoinInvitation, useSwitchInviteAccount } from "../hooks/use-invitation";
import { roleLabels } from "../copy";
import type { InvitationPreview } from "@/types/api";

export function AcceptInvitation() {
  const { token, preview } = useInvitation();
  return <SoftCard><h2 className="font-heading text-2xl font-bold">Rejoindre votre équipe</h2>
    {!token ? <p role="alert" className="mt-4 text-sm">Ouvrez le lien complet reçu dans votre e-mail d’invitation.</p> : preview.isPending ? <p role="status" className="mt-4">Vérification de l’invitation…</p> : preview.error ? <p role="alert" className="mt-4 text-sm text-[var(--error)]">{preview.error.message}</p> : <JoinForm token={token} invitation={preview.data} />}
    <Link className="soft-focus mt-6 inline-flex min-h-11 items-center rounded-lg text-sm text-[var(--brand-hover)]" href="/login">Retour à la connexion</Link>
  </SoftCard>;
}

function JoinForm({ token, invitation }: { token: string; invitation: InvitationPreview }) {
  const session = useSession();
  const join = useJoinInvitation(token, invitation.organization_id);
  const switchAccount = useSwitchInviteAccount();
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const matching = session.data?.user.email === invitation.email;
  return <><p className="mt-4 text-sm leading-relaxed"><strong>{invitation.organization_name}</strong> vous invite en tant que <strong>{roleLabels[invitation.role]}</strong>.</p><p className="mt-2 text-sm break-all">{invitation.email}</p><p className="mt-2 text-xs text-[var(--muted-text)]">Valable jusqu’au {new Date(invitation.expires_at).toLocaleString("fr-FR")}.</p>
    {session.isPending ? <p role="status" className="mt-5">Vérification de votre session…</p> : session.error ? <p role="alert" className="mt-5 text-sm">{session.error.message}</p> : matching ? <SoftButton className="mt-6" disabled={join.isPending} onClick={() => join.mutate({ mode: "accept" })}>{join.isPending ? "Ajout en cours…" : "Rejoindre l’organisation"}</SoftButton> : session.data ? <div className="mt-5"><p className="text-sm break-all">Vous êtes connecté avec {session.data.user.email}. Utilisez le compte destinataire de cette invitation.</p><SoftButton variant="secondary" className="mt-4" disabled={switchAccount.isPending} onClick={() => switchAccount.mutate()}>Changer de compte</SoftButton></div> : <>
      <SoftTabs value={mode} onValueChange={value => { setMode(String(value)); join.reset(); }} className="mt-5"><SoftTabsList aria-label="Compte pour l’invitation"><SoftTabsTrigger value="login">Se connecter</SoftTabsTrigger><SoftTabsTrigger value="register">Créer un compte</SoftTabsTrigger></SoftTabsList>
        <SoftTabsContent value="login"><p className="text-xs text-[var(--muted-text)]">Utilisez le mot de passe de votre compte FactuScan.</p></SoftTabsContent><SoftTabsContent value="register"><p className="text-xs text-[var(--muted-text)]">Votre compte sera rattaché à ce cabinet.</p></SoftTabsContent>
      </SoftTabs>
      <form className="mt-5 space-y-4" onSubmit={event => { event.preventDefault(); join.mutate(mode === "register" ? { mode: "register", full_name: name.trim(), password } : { mode: "login", email: invitation.email, password }); }}><fieldset disabled={join.isPending} className="space-y-4">
        {mode === "register" && <div><label htmlFor="invite-full-name" className="mb-2 block text-sm">Votre nom</label><SoftInput id="invite-full-name" autoComplete="name" required minLength={2} maxLength={100} value={name} onChange={event => setName(event.target.value)} /></div>}
        <div><label htmlFor="invite-account-email" className="mb-2 block text-sm">Adresse e-mail invitée</label><SoftInput id="invite-account-email" type="email" autoComplete="username" value={invitation.email} readOnly /></div>
        <div><label htmlFor="invite-password" className="mb-2 block text-sm">Mot de passe</label><SoftInput id="invite-password" type={showPassword ? "text" : "password"} autoComplete={mode === "register" ? "new-password" : "current-password"} required minLength={mode === "register" ? 10 : 1} maxLength={128} value={password} onChange={event => setPassword(event.target.value)} />{mode === "register" && <p className="mt-2 text-xs text-[var(--muted-text)]">Au moins 10 caractères.</p>}<label className="flex min-h-11 items-center gap-3 text-xs"><input type="checkbox" checked={showPassword} onChange={event => setShowPassword(event.target.checked)} className="size-4 accent-[var(--brand-hover)]" />Afficher le mot de passe</label></div>
        <SoftButton type="submit" disabled={join.isPending}>{join.isPending ? "Ajout en cours…" : mode === "register" ? "Créer mon compte et rejoindre" : "Se connecter et rejoindre"}</SoftButton>
      </fieldset></form>
    </>}
    {(join.error || switchAccount.error) && <p role="alert" className="mt-4 text-sm text-[var(--error)]">{(join.error ?? switchAccount.error)?.message}</p>}
  </>;
}
