import hashlib
from datetime import datetime
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

from openpyxl import load_workbook
from sqlalchemy import select

from app.modules.exports.excel_format import MIME_TYPE
from app.modules.exports.models import ExportRecord
from tests.test_exports import pro
from tests.test_invoices import document_client
from tests.test_reviews import approve, processed, review, save


def test_excel_typed_values_filters_and_export_audit(document_client, db):
    client, query, folder = document_client
    base = processed(document_client, db)
    changed = save(document_client, base, review(document_client, base),
        supplier='=HYPERLINK("example")\x01', invoice_number="0000148", amount_ttc="1150",
        vat=[{"rate": "10", "amount": "50"}, {"rate": "20", "amount": "100"}])
    assert changed.status_code == 200, changed.text
    assert approve(document_client, base).status_code == 200
    processed(document_client, db, number="NOT-VALIDATED")
    pro(db)
    result = client.get("/api/v1/exports/invoices.xlsx" + query +
        f"&client_folder_id={folder}&uploaded_from=2020-01-01&uploaded_to=2099-01-01")
    assert result.status_code == 200
    assert result.headers["content-type"] == MIME_TYPE
    assert result.headers["content-disposition"].endswith('factuscan-factures-validees.xlsx"')
    assert result.headers["cache-control"] == "no-store"
    workbook = load_workbook(BytesIO(result.content))
    assert workbook.sheetnames == ["Factures", "TVA"]
    sheet, vat = workbook["Factures"], workbook["TVA"]
    assert sheet.max_row == 2 and sheet.max_column == 13
    assert sheet["A2"].value == base.rsplit("/", 1)[1]
    assert sheet["C2"].value == '=HYPERLINK("example")' and sheet["C2"].data_type == "s"
    assert sheet["D2"].value == "001234567890123" and sheet["D2"].data_type == "s"
    assert sheet["E2"].value == "0000148" and sheet["E2"].number_format == "@"
    assert sheet["F2"].value == datetime(2026, 11, 1) and sheet["F2"].is_date
    assert sheet["G2"].value == 1000 and sheet["G2"].data_type == "n"
    assert sheet["I2"].value == 150 and sheet["J2"].value == 1150
    assert sheet["K2"].value == "MAD" and sheet["L2"].value
    assert isinstance(sheet["M2"].value, datetime) and sheet["M1"].value.endswith("(UTC)")
    assert sheet.freeze_panes == "A2" and sheet.auto_filter.ref == "A1:M2"
    assert vat.max_row == 3 and vat.auto_filter.ref == "A1:E3"
    assert vat["C2"].value == .1 and vat["C3"].value == .2
    assert vat["D2"].value == 50 and vat["D3"].value == 100
    workbook.close()
    # Inspect actual XLSX XML, independently of the workbook reader: no formulas.
    with ZipFile(BytesIO(result.content)) as archive:
        for name in ["xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml"]:
            root = ElementTree.fromstring(archive.read(name))
            assert root.findall(".//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}f") == []
    record = db.scalar(select(ExportRecord))
    assert record.filters["format"] == "xlsx" and record.invoice_count == 1
    assert record.content_sha256 == hashlib.sha256(result.content).hexdigest()
    assert record.invoice_ids == [base.rsplit("/", 1)[1]]
    assert client.get("/api/v1/exports/invoices.xlsx" + query + "&uploaded_to=2000-01-01").status_code == 409
    assert client.get("/api/v1/exports/invoices.xlsx" + query + "&uploaded_from=2026-01-01&uploaded_to=2025-01-01").status_code == 422
    state = review(document_client, base)
    client.post(base + "/reopen" + query, json={"revision": state["revision"], "reason": "Nouvelle vérification"})
    assert client.get("/api/v1/exports/invoices.xlsx" + query).status_code == 409


def test_excel_credit_amounts_remain_numeric(document_client, db):
    client, query, _ = document_client
    base = processed(document_client, db)
    result = save(document_client, base, review(document_client, base), amount_ht="-1000",
                  amount_ttc="-1200", vat=[{"rate": "20", "amount": "-200"}])
    assert result.status_code == 200 and approve(document_client, base).status_code == 200
    pro(db)
    content = client.get("/api/v1/exports/invoices.xlsx" + query).content
    workbook = load_workbook(BytesIO(content))
    assert workbook["Factures"]["J2"].value == -1200
    assert workbook["Factures"]["J2"].data_type == "n"
    assert workbook["TVA"]["D2"].value == -200
    workbook.close()
