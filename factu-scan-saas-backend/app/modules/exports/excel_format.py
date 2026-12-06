"""Typed Excel workbooks; literal text stays text even when it begins with '='."""
from datetime import date, datetime, timezone
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

MIME_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
MONEY_FORMAT = '#,##0.00;[Red]-#,##0.00'
HEADERS = ["ID facture", "Dossier client", "Fournisseur", "ICE", "Numéro de facture",
           "Date de facture", "Montant HT", "TVA par taux", "Montant TVA", "Montant TTC",
           "Devise", "Validée par", "Validée le (UTC)"]
VAT_HEADERS = ["ID facture", "Numéro de facture", "Taux TVA", "Montant TVA", "Devise"]

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor="5850E6")
BODY_FONT = Font(name="Calibri", size=11, color="3D4852")
STRIPE = PatternFill("solid", fgColor="F0F3F8")


def text_cell(sheet, value):
    # Excel formulas must never be created from invoice/customer-controlled text.
    # Remove only XML-forbidden controls, which cannot be represented in XLSX.
    cell = WriteOnlyCell(sheet, value=ILLEGAL_CHARACTERS_RE.sub("", str(value)))
    cell.data_type, cell.number_format = "s", "@"
    return cell


def sheet_with_header(workbook, name, headers, widths):
    sheet = workbook.create_sheet(name)
    sheet.freeze_panes = "A2"
    sheet.sheet_view.zoomScale = 90
    sheet.sheet_format.defaultRowHeight = 22
    sheet.row_dimensions[1].height = 30
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    cells = [text_cell(sheet, value) for value in headers]
    for cell in cells:
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    sheet.append(cells)
    return sheet


def append_row(sheet, values, index, percentages=()):
    cells = []
    for column, value in enumerate(values, 1):
        cell = text_cell(sheet, value) if isinstance(value, str) else WriteOnlyCell(sheet, value=value)
        cell.font = BODY_FONT
        cell.alignment = Alignment(vertical="top", wrap_text=isinstance(value, str))
        if isinstance(value, datetime):
            cell.number_format = "dd/mm/yyyy hh:mm:ss"
        elif isinstance(value, date):
            cell.number_format = "dd/mm/yyyy"
        elif isinstance(value, Decimal):
            cell.number_format = '0.###%' if column in percentages else MONEY_FORMAT
        if index % 2 == 0:
            cell.fill = STRIPE
        cells.append(cell)
    sheet.append(cells)


def render_excel(rows) -> bytes:
    # Stream worksheet XML to keep memory bounded for up to 10,000 invoices.
    workbook = Workbook(write_only=True)
    workbook.properties.creator = "FactuScan"
    workbook.properties.title = "Factures validées"
    invoices = sheet_with_header(workbook, "Factures", HEADERS,
        [38, 28, 34, 23, 28, 20, 20, 40, 20, 20, 12, 28, 27])
    vat = sheet_with_header(workbook, "TVA", VAT_HEADERS, [38, 28, 18, 22, 12])
    vat_count = 0
    for index, (invoice, approval, folder, actor) in enumerate(rows, 1):
        breakdown = " ; ".join(f"{group['rate']} % : {group['amount']}" for group in approval.vat)
        approved_at = approval.created_at.astimezone(timezone.utc).replace(tzinfo=None)
        append_row(invoices, [str(invoice.id), folder, approval.supplier, approval.ice,
            approval.invoice_number, approval.invoice_date, approval.amount_ht, breakdown,
            approval.amount_vat, approval.amount_ttc, approval.currency, actor, approved_at], index)
        for group in approval.vat:
            vat_count += 1
            append_row(vat, [str(invoice.id), approval.invoice_number, Decimal(group["rate"]) / 100,
                            Decimal(group["amount"]), approval.currency], vat_count, percentages=(3,))
    invoices.auto_filter.ref = f"A1:M{len(rows) + 1}"
    vat.auto_filter.ref = f"A1:E{vat_count + 1}"
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
