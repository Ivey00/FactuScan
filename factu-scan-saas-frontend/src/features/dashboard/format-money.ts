/** Preserve the API's exact decimal cents even above Number.MAX_SAFE_INTEGER. */
export function formatMoney(value: string, currency: string) {
  if (!/^-?\d+(\.\d{1,2})?$/.test(value)) return "—";
  const negative = value.startsWith("-");
  const [whole, fraction = ""] = value.replace(/^-/, "").split(".");
  const integer = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(BigInt(whole));
  try {
    return new Intl.NumberFormat("fr-FR", { style: "currency", currency, minimumFractionDigits: 2, maximumFractionDigits: 2 })
      .formatToParts(negative ? -0 : 0).map(part => part.type === "integer" ? integer : part.type === "fraction" ? fraction.padEnd(2, "0") : part.value).join("");
  } catch { return `${negative ? "−" : ""}${integer},${fraction.padEnd(2, "0")} ${currency}`; }
}
