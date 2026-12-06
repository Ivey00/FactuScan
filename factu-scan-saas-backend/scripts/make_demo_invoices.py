"""Generate a tiny acceptance-test sample; the full academic dataset comes later."""
from datetime import date
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.processing.documents import document_images


def make_pdf(path: Path, number: str, ttc: str):
    canvas = Canvas(str(path), pagesize=A4)
    canvas.setTitle("Facture fictive FactuScan - démonstration")
    canvas.setFont("Helvetica-Bold", 19)
    canvas.drawString(45, 790, "FOURNISSEUR : ATLAS SERVICES SARL")
    canvas.setFont("Helvetica", 16)
    for index, line in enumerate([
        "ICE : 001234567890123", f"FACTURE N: {number}",
        f"Date : {date.today():%d/%m/%Y}", "Client : Cabinet Exemple",
        "Total HT : 1 000,00 MAD", "TVA 20% : 200,00 MAD", f"Total TTC : {ttc} MAD",
    ]):
        canvas.drawString(45, 735 - index * 55, line)
    canvas.setFont("Helvetica", 10)
    canvas.drawString(45, 100, "DOCUMENT FICTIF - uniquement pour les essais FactuScan")
    canvas.save()


def main():
    destination = Path(__file__).resolve().parents[2] / "datasets" / "demo"
    destination.mkdir(parents=True, exist_ok=True)
    for name, number, ttc in [("facture-demo.pdf", "DEMO-001", "1 200,00"),
                               ("facture-incoherente.pdf", "DEMO-002", "1 300,00")]:
        path = destination / name
        if not path.exists():
            make_pdf(path, number, ttc)
    image_path = destination / "facture-scan.png"
    if not image_path.exists():
        pages = document_images(destination / "facture-demo.pdf", "application/pdf")
        try:
            image = next(pages)
            image.save(image_path, "PNG")
            image.close()
        finally:
            pages.close()
    print("Demo samples available in datasets/demo (existing samples preserved).")


if __name__ == "__main__":
    main()
