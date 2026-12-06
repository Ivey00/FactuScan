export const invoiceStatuses = {
  pending: { label: "En attente", color: "text-[var(--muted-text)]" },
  read: { label: "Lue", color: "text-[var(--success)]" },
  requires_validation: { label: "À valider", color: "text-[var(--warning)]" },
  validated: { label: "Validée", color: "text-[var(--success)]" },
  failed: { label: "Échec du traitement", color: "text-[var(--error)]" },
  rejected: { label: "Écartée", color: "text-[var(--muted-text)]" },
} as const;

export const fieldLabels = {
  supplier: "Fournisseur", ice: "ICE", invoice_number: "Numéro de facture", invoice_date: "Date de facture",
  amount_ht: "Montant HT", amount_ttc: "Montant TTC", currency: "Devise",
} as const;
