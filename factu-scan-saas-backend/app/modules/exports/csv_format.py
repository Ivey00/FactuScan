import csv
from io import StringIO
import json

COLUMNS = ["invoice_id", "client", "supplier", "ice", "invoice_number", "invoice_date",
           "amount_ht", "vat_by_rate", "amount_vat", "amount_ttc", "currency", "validated_by", "validated_at"]


def safe_text(value: str) -> str:
    # Quoting alone does not prevent spreadsheet formula execution.
    probe = value.lstrip(" \t\r\n\ufeff\u200b")
    return "'" + value if probe.startswith(("=", "+", "-", "@")) else value


def render_csv(rows) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";", lineterminator="\r\n")
    writer.writerow(COLUMNS)
    for invoice, approval, folder, actor in rows:
        writer.writerow([str(invoice.id), safe_text(folder), safe_text(approval.supplier), approval.ice,
            safe_text(approval.invoice_number), approval.invoice_date.isoformat(), format(approval.amount_ht, ".2f"),
            json.dumps(approval.vat, ensure_ascii=False, separators=(",", ":")), format(approval.amount_vat, ".2f"),
            format(approval.amount_ttc, ".2f"), approval.currency, safe_text(actor), approval.created_at.isoformat()])
    return output.getvalue().encode("utf-8-sig")
