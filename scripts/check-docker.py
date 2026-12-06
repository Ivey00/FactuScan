"""Run inside the backend container: python check_docker.py.

Exercises the real API, database, shared original storage, Celery and French OCR.
Creates a unique test tenant and removes only that tenant after completion.
"""
from datetime import date
from io import BytesIO
import subprocess
import sys
import time
from uuid import uuid4

import httpx
import pypdfium2 as pdfium
import pytesseract
from reportlab.pdfgen import canvas

from app.core.config import get_settings
from app.ml.model_loader import load_model


def checked(response):
    response.raise_for_status()
    return response.json()


def main():
    settings = get_settings()
    assert "fra" in pytesseract.get_languages(), "French Tesseract data missing"
    assert load_model(settings.ml_model_path) is not None, "Packaged ML model is incompatible"
    email = f"ui-{uuid4()}@example.com"
    password = str(uuid4())
    registered = False
    try:
        with httpx.Client(base_url="http://127.0.0.1:8000", timeout=30,
                          headers={"Origin": settings.frontend_url}) as api:
            assert checked(api.get("/ready"))["status"] == "ready"
            auth = checked(api.post("/api/v1/auth/register", json={
                "email": email, "password": password, "full_name": "Docker smoke test",
                "organization_name": "Docker test - fictitious invoices",
            }))
            registered = True
            organization = auth["organizations"][0]["id"]
            query = {"organization_id": organization}
            folder = checked(api.post("/api/v1/clients", params=query, json={"name": "Docker test"}))
            pdf = BytesIO()
            document = canvas.Canvas(pdf)
            document.setFont("Helvetica", 18)
            for index, line in enumerate([
                "FACTURE FICTIVE - DOCKER TEST", "Fournisseur : Atelier Docker SARL",
                "ICE : 001234567890123", "Facture : DOCKER-2026-001",
                f"Date : {date.today():%d/%m/%Y}", "Total HT : 1000.00 MAD",
                "TVA 20% : 200.00 MAD", "Total TTC : 1200.00 MAD",
            ]):
                document.drawString(45, 780 - index * 55, line)
            document.save()
            # Rasterize the PDF so success requires Tesseract, not PDF text extraction.
            with pdfium.PdfDocument(pdf.getvalue()) as rendered:
                page = rendered[0]
                bitmap = page.render(scale=2)
                image = bitmap.to_pil()
                png = BytesIO()
                image.save(png, format="PNG")
                image.close()
                bitmap.close()
                page.close()
            payload = png.getvalue()
            invoice = checked(api.post("/api/v1/invoices", params=query,
                data={"client_folder_id": folder["id"]},
                files={"file": ("docker-test.png", payload, "image/png")}))
            route = f"/api/v1/invoices/{invoice['id']}"
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                detail = checked(api.get(route, params=query))
                if detail["status"] == "failed":
                    raise AssertionError(detail["processing_error"])
                if detail["status"] in {"read", "requires_validation"}:
                    break
                time.sleep(2)
            else:
                raise AssertionError("Worker did not complete OCR within 150 seconds")
            assert "DOCKER" in detail["extraction"]["raw_text"].upper()
            assert detail["extraction"]["fields"]["amount_ttc"]["value"] == "1200.00"
            original = api.get(route + "/file", params=query)
            original.raise_for_status()
            assert original.content == payload, "Stored original differs from uploaded PNG"
            api.post("/api/v1/auth/logout").raise_for_status()
            checked(api.post("/api/v1/auth/login", json={"email": email, "password": password}))
            assert checked(api.get(route, params=query))["id"] == invoice["id"]
            print("PASS: registration, login, migrations, upload, Celery, French OCR, ML model and original download")
    finally:
        if registered:
            subprocess.run([sys.executable, "-m", "scripts.cleanup_ui_account"],
                           input=email, text=True, check=True)
            print("Removed the generated test tenant and its uploaded original")


if __name__ == "__main__":
    main()
