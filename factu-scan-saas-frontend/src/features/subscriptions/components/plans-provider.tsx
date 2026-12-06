"use client";

import { createContext, useContext, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Check, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { SoftButton } from "@/components/ui/soft/soft-button";
import { SoftCard } from "@/components/ui/soft/soft-card";
import { sessionKey } from "@/features/auth/hooks/use-auth";
import type { AuthSession, Organization } from "@/features/auth/types";
import { ApiError, apiRequest, organizationQuery } from "@/lib/api-client";

const planErrors = new Set(["folder_limit", "member_limit", "pro_required", "page_quota"]);
const PlansContext = createContext<{
  showPlans: (reason?: string) => void;
  handlePlanError: (error: Error) => void;
} | null>(null);

export function usePlans() {
  const context = useContext(PlansContext);
  if (!context) throw new Error("Plans context is unavailable");
  return context;
}

const offers = [
  { name: "Gratuit", plan: "free", description: "Pour démarrer votre activité.",
    features: ["50 pages par mois", "1 dossier client", "1 utilisateur", "Lecture OCR et validation des factures"] },
  { name: "Pro", plan: "pro", description: "Pour travailler avec tous vos clients et votre équipe.",
    features: ["2 000 pages par mois", "Plusieurs dossiers clients", "Invitations de collègues", "Exports Excel et CSV des factures validées"] },
] as const;

export function PlansProvider({ organization, children }: { organization: Organization; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const cache = useQueryClient();
  const activate = useMutation({
    mutationFn: () => apiRequest<Organization>(`/subscription/activate-pro?${organizationQuery(organization.id)}`, { method: "POST" }),
    onSuccess: async (updated) => {
      cache.setQueryData<AuthSession | null>(sessionKey, session => session ? {
        ...session, organizations: session.organizations.map(item => item.id === updated.id ? updated : item),
      } : session);
      await Promise.all([
        cache.invalidateQueries({ queryKey: sessionKey }),
        ...["usage", "export-preview", "team", "invitations"].map(key => cache.invalidateQueries({ queryKey: [key, organization.id] })),
      ]);
      setOpen(false);
      toast.success("Le plan Pro est actif. Vous pouvez reprendre votre action.");
    },
  });
  const showPlans = (message = "") => {
    activate.reset();
    setReason(message);
    setOpen(true);
  };
  const handlePlanError = (error: Error) => {
    if (organization.plan === "free" && error instanceof ApiError && planErrors.has(error.code)) showPlans(error.message);
  };
  return <PlansContext value={{ showPlans, handlePlanError }}>
    {children}
    <Dialog open={open} onOpenChange={value => { if (!activate.isPending) setOpen(value); }}>
      <DialogContent showCloseButton={false} className="max-h-[90dvh] overflow-y-auto rounded-3xl bg-[var(--surface)] p-6 text-[var(--text)] sm:max-w-3xl sm:p-8">
        <DialogHeader>
          <DialogTitle className="font-heading pr-2 text-2xl font-bold">Choisir votre plan</DialogTitle>
          <DialogDescription className="mt-2 text-base leading-relaxed text-[var(--muted-text)]">{reason || `Choisissez l’offre adaptée à ${organization.name}.`}</DialogDescription>
        </DialogHeader>
        <p className="rounded-2xl border border-[var(--brand-hover)]/25 p-4 text-base leading-relaxed">Pro est disponible sans paiement pour le moment. Son activation est immédiate, sans carte bancaire ni prélèvement.</p>
        <div className="grid gap-5 sm:grid-cols-2">
          {offers.map(offer => {
            const current = organization.plan === offer.plan;
            return <SoftCard key={offer.plan} className={`flex flex-col p-5 ${offer.plan === "pro" ? "border-2 border-[var(--brand-hover)]" : "border border-[var(--text)]/15"}`}>
              <h3 className="font-heading flex items-center gap-2 text-xl font-bold">{offer.plan === "pro" && <Sparkles size={22} aria-hidden="true" />}{offer.name}</h3>
              <p className="mt-3 text-base text-[var(--muted-text)]">{offer.description}</p>
              <ul className="my-5 flex-1 space-y-3">{offer.features.map(feature => <li key={feature} className="flex gap-2 text-base"><Check size={20} className="mt-0.5 shrink-0 text-[var(--success)]" aria-hidden="true" />{feature}</li>)}</ul>
              {current ? <SoftButton variant="secondary" disabled>Plan actuel</SoftButton>
                : offer.plan === "pro" ? <SoftButton disabled={organization.role !== "owner" || activate.isPending} onClick={() => activate.mutate()}>{activate.isPending ? "Activation…" : "Choisir Pro"}</SoftButton>
                : <p className="text-base text-[var(--muted-text)]">Votre plan Pro est déjà actif.</p>}
            </SoftCard>;
          })}
        </div>
        {organization.role !== "owner" && organization.plan === "free" && <p className="text-base text-[var(--muted-text)]">Demandez au propriétaire de votre organisation d’activer Pro.</p>}
        {activate.error && <p role="alert" className="text-base text-[var(--error)]">{activate.error.message}</p>}
        <SoftButton variant="secondary" className="justify-self-end" disabled={activate.isPending} onClick={() => setOpen(false)}>Fermer</SoftButton>
      </DialogContent>
    </Dialog>
  </PlansContext>;
}

export function PlansButton({ className }: { className?: string }) {
  const { showPlans } = usePlans();
  return <SoftButton variant="secondary" className={className} onClick={() => showPlans()}>Voir les offres</SoftButton>;
}
