"""Five distinct original ReportLab invoice templates, sharing financial content."""
from datetime import date

from reportlab.lib.colors import HexColor, white
from reportlab.pdfgen.canvas import Canvas


def money(value, english=False):
    result = f"{float(value):,.2f}"
    return result if english else result.replace(",", " ").replace(".", ",")


def render_pdf(path, invoice):
    layout = invoice["layout"]
    english = layout == "english"
    canvas = Canvas(str(path), pagesize=(595, 842), invariant=1, pageCompression=1)
    canvas.setTitle(f"Facture fictive {invoice['source_id']}")
    palette = {"classic": "#334D68", "two_columns": "#5A4088", "english": "#24786B",
               "sidebar": "#964C24", "minimal": "#333333"}
    accent = HexColor(palette[layout])

    def text(x, y, value, size=11, bold=False, color=None):
        canvas.setFillColor(color or HexColor("#242C35"))
        canvas.setFont("Times-Bold" if bold and layout == "minimal" else "Times-Roman" if layout == "minimal"
                       else "Helvetica-Bold" if bold else "Helvetica", size)
        canvas.drawString(x, y, value)

    def right(x, y, value, size=11, bold=False):
        canvas.setFillColor(HexColor("#242C35"))
        canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        canvas.drawRightString(x, y, value)

    def box(x, y, width, height):
        canvas.setFillColor(HexColor("#F0F2F6"))
        canvas.roundRect(x, y, width, height, 8, fill=1, stroke=0)

    if layout == "sidebar":
        canvas.setFillColor(accent)
        canvas.rect(0, 0, 16, 842, fill=1, stroke=0)
        canvas.setFillColor(HexColor("#FAF1EB"))
        canvas.rect(28, 505, 245, 220, fill=1, stroke=0)
    elif layout == "two_columns":
        canvas.setFillColor(accent)
        canvas.rect(0, 815, 595, 27, fill=1, stroke=0)
        box(30, 520, 260, 180)
        box(305, 520, 260, 180)
    elif layout == "english":
        canvas.setStrokeColor(accent)
        canvas.setLineWidth(4)
        canvas.line(35, 812, 560, 812)

    header_size = 15 if len(invoice["supplier"]) > 26 else 18
    text(38, 780, invoice["supplier"], header_size, True, accent)
    text(38, 758, "Services professionnels / Professional services", 9)
    if layout == "minimal":
        text(355, 788, "FACTURE", 25, True, accent)
        text(355, 756, "Reference facture", 11)
        text(355, 735, invoice["invoice_number"], 13, True)
        text(355, 710, "Date : " + date.fromisoformat(invoice["invoice_date"]).strftime("%d/%m/%Y"), 10)
    else:
        text(355, 746, "INVOICE" if english else "FACTURE", 22, True, accent)
        label = "Invoice Number" if english else "Facture N°" if layout != "sidebar" else "N° de facture"
        text(330, 720, label + " : " + invoice["invoice_number"], 10, True)
        text(330, 700, ("Issue date : " if english else "Date d'emission : ") + date.fromisoformat(invoice["invoice_date"]).strftime("%d/%m/%Y"), 10)
    # Swap issuer/buyer in one layout to prevent positional memorization.
    issuer_x, buyer_x = (315, 40) if layout == "minimal" else (40, 315)
    text(issuer_x, 660, "SUPPLIER" if english else "EMETTEUR" if layout == "minimal" else "FOURNISSEUR", 11, True, accent)
    text(issuer_x, 637, invoice["supplier"], 10, True)
    text(issuer_x, 616, "18, Rue des Jardins", 10)
    text(issuer_x, 597, invoice["city"] + ", Maroc", 10)
    text(issuer_x, 576, "ICE : " + invoice["ice"], 11)
    text(issuer_x, 555, "contact@fournisseur.example.test", 9)
    text(buyer_x, 660, "BILL TO" if english else "CLIENT", 11, True, accent)
    text(buyer_x, 637, invoice["customer"], 10, True)
    text(buyer_x, 616, "25, Avenue des Fleurs", 10)
    text(buyer_x, 597, "Rabat, Maroc", 10)
    text(buyer_x, 576, "ICE : " + invoice["customer_ice"], 11)
    text(buyer_x, 555, "service@client.example.test", 9)
    canvas.setFillColor(accent)
    canvas.rect(35, 487, 525, 28, fill=1, stroke=0)
    for x, value in [(43, "Description"), (280, "Qty" if english else "Qte"),
                     (355, "Unit HT" if english else "P.U. HT"), (475, "Total HT")]:
        text(x, 497, value, 10, True, white)
    y = 467
    for item in invoice["items"]:
        text(43, y, item["description"], 10)
        text(285, y, str(item["quantity"]), 10)
        right(420, y, money(item["unit"], english), 10)
        right(550, y, money(item["amount"], english), 10)
        canvas.setStrokeColor(HexColor("#DCE0E6"))
        canvas.setLineWidth(.4)
        canvas.line(35, y - 10, 560, y - 10)
        y -= 27
    total_x = 42 if layout == "sidebar" else 310
    value_x = 295 if layout == "sidebar" else 550
    y = 240
    text(total_x, y, "Subtotal" if english else "Total HT", 11, True)
    right(value_x, y, money(invoice["amount_ht"], english) + " " + invoice["currency"], 11)
    for group in invoice["vat"]:
        y -= 25
        text(total_x, y, ("VAT" if english else "TVA") + f" ({group['rate']} %)", 11)
        right(value_x, y, money(group["amount"], english) + " " + invoice["currency"], 11)
    y -= 30
    label = "Amount due" if english else "Net a payer" if layout == "minimal" else "Total TTC"
    text(total_x, y, label, 13, True, accent)
    right(value_x, y, money(invoice["amount_ttc"], english) + " " + invoice["currency"], 13, True)
    text(40, 102, "Payment: bank transfer" if english else "Paiement : virement bancaire", 9)
    text(40, 83, "Merci pour votre confiance / Thank you", 9)
    text(40, 58, invoice["supplier"] + " | " + invoice["city"], 9)
    text(40, 35, "DOCUMENT FICTIF - DEMONSTRATION - AUCUNE VALEUR COMPTABLE", 8)
    canvas.save()
