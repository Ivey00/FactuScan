import { Suspense } from "react";
import { InvoiceRoute } from "@/features/invoices/components/invoice-route";

export const instant = false;

export default function InvoicePage() {
  return <Suspense fallback={<p role="status">Chargement de la facture…</p>}><InvoiceRoute /></Suspense>;
}
