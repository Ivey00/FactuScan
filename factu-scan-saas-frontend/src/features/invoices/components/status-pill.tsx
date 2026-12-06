import { CircleCheck, Clock3, CircleAlert, FileCheck } from "lucide-react";
import { invoiceStatuses } from "../copy";
import type { InvoiceStatus } from "../types";

export function StatusPill({ status }: { status: InvoiceStatus }) {
  const value = invoiceStatuses[status];
  const Icon = status === "pending" ? Clock3 : status === "failed" || status === "requires_validation" ? CircleAlert : status === "validated" ? CircleCheck : FileCheck;
  return <span key={status} className={`status-pill motion-feedback inline-flex items-center gap-1.5 rounded-full px-2.5 py-1.5 whitespace-nowrap text-xs font-semibold ${value.color}`}><Icon size={16} aria-hidden="true" />{value.label}</span>;
}
