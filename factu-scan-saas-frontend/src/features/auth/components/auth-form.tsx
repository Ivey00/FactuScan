"use client";

import Link from "next/link";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, Eye, EyeOff, LoaderCircle } from "lucide-react";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { SoftInput } from "@/components/ui/soft/soft-input";
import { useAuthenticate } from "../hooks/use-auth";
import { authCopy } from "../copy";

const schema = (register: boolean) => z.object({
  email: z.email("Saisissez une adresse e-mail valide."),
  password: z.string().min(register ? 10 : 1, register ? "Utilisez au moins 10 caractères." : "Saisissez votre mot de passe.").max(128, "128 caractères maximum."),
  full_name: register ? z.string().trim().min(2, "Saisissez votre nom.").max(100) : z.string(),
  organization_name: register ? z.string().trim().min(2, "Saisissez le nom de votre cabinet.").max(150) : z.string(),
});
type FormValues = z.infer<ReturnType<typeof schema>>;

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const isRegister = mode === "register";
  const copy = authCopy[mode];
  const [showPassword, setShowPassword] = useState(false);
  const mutation = useAuthenticate(mode);
  const { register, handleSubmit, formState: { errors } } = useForm<FormValues>({
    resolver: zodResolver(schema(isRegister)),
    defaultValues: { email: "", password: "", full_name: "", organization_name: "" },
  });
  const fields = [
    ...(isRegister ? [{ name: "full_name" as const, label: "Votre nom", autoComplete: "name" },
      { name: "organization_name" as const, label: "Nom du cabinet ou de l’entreprise", autoComplete: "organization" }] : []),
    { name: "email" as const, label: "Adresse e-mail professionnelle", autoComplete: "email" },
  ];

  return <SoftCard>
    <p className="text-[11px] font-bold tracking-[0.17em] text-[var(--muted-text)]">{copy.eyebrow}</p>
    <h2 className="font-heading mt-3 text-2xl leading-tight font-bold tracking-tight">{copy.title}</h2>
    <p className="mt-3 text-sm leading-relaxed text-[var(--muted-text)]">{copy.description}</p>
    <form onSubmit={handleSubmit((values) => mutation.mutate(values))} className="mt-8 space-y-5" noValidate>
      <fieldset disabled={mutation.isPending} className="space-y-5 disabled:opacity-70">
        <legend className="sr-only">{isRegister ? "Informations d’inscription" : "Identifiants de connexion"}</legend>
        {fields.map((field) => <div key={field.name}>
          <label htmlFor={field.name} className="mb-2 block text-sm font-medium">{field.label}</label>
          <SoftInput id={field.name} type={field.name === "email" ? "email" : "text"} autoComplete={field.autoComplete}
            aria-invalid={!!errors[field.name]} aria-describedby={errors[field.name] ? `${field.name}-error` : undefined}
            {...register(field.name)} />
          {errors[field.name] && <p id={`${field.name}-error`} className="mt-2 text-sm text-[var(--error)]">{errors[field.name]?.message}</p>}
        </div>)}
        <div>
          <label htmlFor="password" className="mb-2 block text-sm font-medium">Mot de passe</label>
          <div className="relative">
            <SoftInput id="password" type={showPassword ? "text" : "password"} className="pr-14"
              autoComplete={isRegister ? "new-password" : "current-password"} aria-invalid={!!errors.password}
              aria-describedby="password-help" {...register("password")} />
            <button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? "Masquer le mot de passe" : "Afficher le mot de passe"}
              aria-pressed={showPassword} className="soft-focus absolute top-0 right-1 flex size-12 items-center justify-center rounded-xl text-[var(--muted-text)]">
              {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
            </button>
          </div>
          <p id="password-help" className={`mt-2 text-xs ${errors.password ? "text-[var(--error)]" : "text-[var(--muted-text)]"}`}>
            {errors.password?.message ?? (isRegister ? "Au moins 10 caractères." : "Votre mot de passe reste confidentiel.")}
          </p>
        </div>
        {mutation.error && <p role="alert" className="rounded-xl border border-[var(--error)]/30 p-3 text-sm text-[var(--error)]">{mutation.error.message}</p>}
        <SoftButton type="submit" disabled={mutation.isPending} className="w-full gap-3">
          {mutation.isPending ? <><LoaderCircle className="animate-spin" aria-hidden="true" />{copy.pending}</> : <>{copy.submit}<ArrowRight aria-hidden="true" /></>}
        </SoftButton>
      </fieldset>
    </form>
    {isRegister && <p className="mt-4 text-center text-xs text-[var(--muted-text)]">Démarrez avec le plan Gratuit : 50 pages par mois, 1 utilisateur.</p>}
    <p className="mt-7 text-center text-sm text-[var(--muted-text)]">{copy.alternate}<br /><Link href={copy.href} className="soft-focus mt-1 inline-flex min-h-11 items-center rounded-md font-semibold text-[var(--brand-hover)] underline-offset-4 hover:underline">{copy.link}</Link></p>
  </SoftCard>;
}
