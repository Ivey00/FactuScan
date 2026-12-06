export function formatAmount(value: string | null | undefined): string | undefined {
  if (!value) return undefined;
  const number = Number(value);
  return Number.isFinite(number)
    ? new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(number)
    : value;
}

export function formatInvoiceDate(value: string | null | undefined): string | undefined {
  if (!value) return undefined;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat("fr-FR", { timeZone: "UTC" }).format(date);
}
