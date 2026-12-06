from contextlib import nullcontext
from io import BytesIO
from pathlib import Path
from uuid import UUID

import pytest
from reportlab.pdfgen.canvas import Canvas

from app.core.config import BACKEND_ROOT
from app.processing.documents import document_images
from app.processing.extractor import extract
from app.processing.ocr import read_page
from app.processing.pdf_text import reliable_pdf_pages
from app.processing.pipeline import process_invoice
from tests.document_helpers import invoice_pdf
from tests.test_invoices import document_client, upload  # noqa: F401


@pytest.mark.parametrize("mode", ["pdf_text", "ocr"])
def test_reported_pdf_both_paths(mode):
    path = BACKEND_ROOT.parent / "datasets/generated/facture-img.pdf"
    if not path.is_file():
        pytest.skip("User-supplied regression PDF is not present in this checkout")
    lines = []
    if mode == "pdf_text":
        pages = reliable_pdf_pages(path)
        assert pages, "The reported digital PDF has a usable text layer"
        for page_lines, _ in pages.values():
            lines.extend(page_lines)
    else:
        for page, image in enumerate(document_images(path, "application/pdf"), 1):
            with image:
                page_lines, _ = read_page(image, page)
            lines.extend(page_lines)
    fields = extract(lines)
    assert fields.supplier.value == "NOVA STUDIO"
    assert fields.ice.value == "003456789000027"
    assert fields.invoice_number.value == "NS-2026-0148"
    assert fields.invoice_date.value == "2026-11-01"
    assert fields.amount_ht.value == "13400.00"
    assert fields.amount_ttc.value == "16080.00"
    assert fields.currency.value == "MAD"
    assert fields.vat[0].rate == "20" and fields.vat[0].amount.value == "2680.00"
    assert fields.amount_ttc.source == mode


def test_digital_and_scanned_pdf_pipeline_and_reprocessing(document_client, db):
    client, query, _ = document_client
    first = upload(document_client).json()
    invoice_id = UUID(first["id"])
    process_invoice(invoice_id, session_factory=lambda: nullcontext(db))
    detail = client.get(f"/api/v1/invoices/{invoice_id}" + query).json()
    assert detail["extraction"]["fields"]["amount_ttc"]["source"] == "pdf_text"
    assert client.post(f"/api/v1/invoices/{invoice_id}/reprocess" + query).status_code == 202
    assert client.post(f"/api/v1/invoices/{invoice_id}/reprocess" + query).status_code == 409
    process_invoice(invoice_id, session_factory=lambda: nullcontext(db))
    assert client.get("/api/v1/usage" + query).json()["pages"] == 1
    from app.modules.invoices.models import Invoice
    saved = db.get(Invoice, invoice_id)
    saved.status = "validated"
    db.commit()
    assert client.post(f"/api/v1/invoices/{invoice_id}/reprocess" + query).status_code == 409
    original = BytesIO(invoice_pdf())
    import pypdfium2 as pdfium
    from app.processing.documents import PDF_LOCK
    with PDF_LOCK, pdfium.PdfDocument(original) as pdf:
        page = pdf[0]
        bitmap = page.render(scale=2)
        image = bitmap.to_pil().convert("RGB")
        bitmap.close()
        page.close()
    scanned = BytesIO()
    image.save(scanned, "PDF", resolution=144)
    image.close()
    second = upload(document_client, scanned.getvalue(), filename="scanned.pdf").json()
    process_invoice(UUID(second["id"]), session_factory=lambda: nullcontext(db))
    scan_detail = client.get(f"/api/v1/invoices/{second['id']}" + query).json()
    assert scan_detail["extraction"]["fields"]["amount_ttc"]["source"] == "ocr"
    assert scan_detail["extraction"]["fields"]["amount_ttc"]["value"] == "1200.00"


def test_sparse_text_overlay_does_not_hide_a_scanned_invoice(tmp_path):
    from reportlab.lib.utils import ImageReader
    from PIL import Image
    destination = tmp_path / "overlay.pdf"
    canvas = Canvas(str(destination))
    canvas.drawImage(ImageReader(Image.new("RGB", (800, 1100), "white")), 0, 0, width=595, height=842)
    canvas.drawString(20, 800, "A decorative header with a fairly long company slogan and address details only")
    canvas.save()
    assert reliable_pdf_pages(destination) == {}


def test_calculated_ttc_is_persisted_as_review_required(document_client, db):
    client, query, _ = document_client
    output = BytesIO()
    canvas = Canvas(output)
    for index, text in enumerate(["Fournisseur: Exemple Services SARL", "ICE: 001234567890123",
            "Facture N: CALC-001", "Date: 01/11/2026", "Total HT 1000,00 MAD", "TVA 20% 200,00 MAD"]):
        canvas.drawString(40, 780 - index * 40, text)
    canvas.save()
    invoice = upload(document_client, output.getvalue()).json()
    process_invoice(UUID(invoice["id"]), session_factory=lambda: nullcontext(db))
    detail = client.get(f"/api/v1/invoices/{invoice['id']}" + query).json()
    assert detail["status"] == "requires_validation"
    field = detail["extraction"]["fields"]["amount_ttc"]
    assert field["value"] == "1200.00" and field["source"] == "inferred"
    assert field["confidence"] <= 0.55
    assert "inferred_value" in {issue["code"] for issue in detail["issues"]}
