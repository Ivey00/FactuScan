import type { ApiKeyCreate } from "@/types/api";

export const scopeLabels: Record<ApiKeyCreate["scopes"][number], string> = {
  "invoices:read": "Lire les factures, champs extraits et originaux",
  "invoices:upload": "Déposer des factures",
  "clients:read": "Consulter les dossiers clients",
  "usage:read": "Consulter le quota de pages",
  "exports:read": "Télécharger les exports validés (plan Pro)",
};
export const keyStatus = { active: "Active", expired: "Expirée", revoked: "Révoquée" };
