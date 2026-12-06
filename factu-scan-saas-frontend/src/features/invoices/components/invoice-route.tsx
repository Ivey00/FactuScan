"use client";

import { useParams } from "next/navigation";
import { InvoiceDetail } from "./invoice-detail";

export function InvoiceRoute() {
  const { id } = useParams<{ id: string }>();
  return <InvoiceDetail id={id} />;
}
