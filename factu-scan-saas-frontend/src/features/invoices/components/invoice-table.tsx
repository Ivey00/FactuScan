import Link from "next/link";
import { EmptyState } from "@/components/ui/bento";
import { FileScan } from "lucide-react";
import type { InvoiceView } from "../types";
import { StatusPill } from "./status-pill";

export function InvoiceTable({ invoices }: { invoices: InvoiceView[] }) {
  if (!invoices.length) return <EmptyState Icon={FileScan} title="Aucune facture pour le moment">Déposez un document ou modifiez vos filtres.</EmptyState>;
  return <div className="mt-3 overflow-x-auto rounded-xl" role="region" aria-label="Liste des factures" tabIndex={0}><table className="w-full min-w-[480px] text-left text-sm">
    <caption className="sr-only">Factures de votre organisation</caption>
    <thead className="bg-[var(--background)] text-xs text-[var(--muted-text)]"><tr><th scope="col" className="px-3 py-3 font-medium">Document</th><th scope="col" className="px-4 py-3 font-medium">État</th><th scope="col" className="px-3 py-3 text-right font-medium">Pages</th></tr></thead>
    <tbody key={invoices.map(invoice => invoice.id).join("|")} className="table-enter">{invoices.map((invoice) => <tr key={invoice.id} className="border-t border-border transition-colors hover:bg-[var(--background)]">
      <td className="px-3 py-4"><Link href={`/invoices/${invoice.id}`} className="soft-focus inline-block max-w-72 rounded-lg py-1 font-medium break-all text-[var(--brand-hover)] underline-offset-4 hover:underline">{invoice.original_filename}</Link><p className="text-xs text-[var(--muted-text)]">{new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" }).format(new Date(invoice.created_at))}</p></td>
      <td className="px-4 py-3"><StatusPill status={invoice.status} /></td><td className="px-3 py-4 text-right tabular-nums">{invoice.page_count}</td>
    </tr>)}</tbody>
  </table></div>;
}
