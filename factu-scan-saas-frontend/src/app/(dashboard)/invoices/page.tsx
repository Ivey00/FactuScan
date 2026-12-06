import { Suspense } from "react";
import { InvoicesWorkspace } from "@/features/invoices/components/invoices-workspace";

export const instant = false;

export default function InvoicesPage() {
  return <Suspense fallback={<p role="status">Chargement des factures…</p>}><InvoicesWorkspace /></Suspense>;
}
