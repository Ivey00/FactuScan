from io import BytesIO

from PIL import Image
from reportlab.pdfgen.canvas import Canvas


def invoice_pdf(number="FAC-2026-001", ttc="1 200,00") -> bytes:
    output = BytesIO()
    canvas = Canvas(output, pagesize=(595, 842), invariant=1)
    canvas.setFont("Helvetica", 16)
    for index, text in enumerate([
        "FOURNISSEUR : ATLAS SERVICES SARL", "ICE : 001234567890123",
        f"FACTURE N: {number}", "Date : 01/11/2026", "Client : Cabinet Exemple",
        "Total HT : 1 000,00 MAD", "TVA 20% : 200,00 MAD", f"Total TTC : {ttc} MAD",
    ]):
        canvas.drawString(45, 780 - index * 55, text)
    canvas.save()
    return output.getvalue()


def blank_png() -> bytes:
    output = BytesIO()
    Image.new("RGB", (800, 1000), "white").save(output, "PNG")
    return output.getvalue()
