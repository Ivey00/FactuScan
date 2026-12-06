export type { InvoiceView, InvoiceDetail, InvoicePage, ExtractedField, ExtractedFields, UsageView } from "@/types/api";
export type InvoiceStatus = import("@/types/api").InvoiceView["status"];
export type InvoiceFilters = { page: number; search: string; status: string; client: string };
