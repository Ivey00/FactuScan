import json

import numpy as np
import pytest
from PIL import Image

from app.core.config import BACKEND_ROOT
from app.processing.extractor import extract
from app.processing.ocr import read_page
from app.processing.preprocessing import noise_level, primary_image


def test_reported_noise_scan_recovers_all_fields_with_real_french_ocr():
    root = BACKEND_ROOT.parent / "datasets/synthetic-v1"
    path = root / "documents/FS-000011-noise.png"
    if not path.is_file():
        pytest.skip("Generate the synthetic dataset for the full reported-image regression")
    truth = json.loads((root / "ground_truth/FS-000011.json").read_text(encoding="utf-8"))
    with Image.open(path) as image:
        lines, tokens = read_page(image, 1)
    fields = extract(lines)
    assert len(tokens) > 50
    for name in ["supplier", "ice", "invoice_number", "invoice_date", "amount_ht", "amount_ttc", "currency"]:
        assert getattr(fields, name).value == truth[name], name
    assert {(v.rate, v.amount.value) for v in fields.vat} == {(v["rate"], v["amount"]) for v in truth["vat"]}
    assert all(0 <= token["confidence"] <= 1 and 0 <= token["x"] <= 1 and 0 <= token["y"] <= 1 for token in tokens)


def test_noise_gate_does_not_treat_clean_white_paper_as_noise():
    clean = np.full((300, 300), 245, dtype=np.uint8)
    clean[100:110, 30:270] = 30
    noisy = np.clip(clean.astype(float) + np.random.default_rng(42).normal(0, 25, clean.shape), 0, 255).astype(np.uint8)
    assert noise_level(clean) < 3 and noise_level(noisy) >= 3
    assert primary_image(noisy).shape == noisy.shape


def test_poor_primary_ocr_retries_without_mixing_passes(monkeypatch):
    def data(text):
        return {"text": text, "conf": [90] * len(text), "block_num": [1] * len(text), "par_num": [1] * len(text),
                "line_num": list(range(len(text))), "left": [5] * len(text), "top": [10] * len(text),
                "width": [20] * len(text), "height": [10] * len(text)}
    calls = []
    def recognize(*args, **kwargs):
        calls.append(kwargs)
        return data([]) if len(calls) == 1 else data(["Facture"] * 15)
    monkeypatch.setattr("app.processing.ocr.pytesseract.image_to_data", recognize)
    _, tokens = read_page(Image.new("RGB", (800, 1000), "white"), 1)
    assert len(calls) == 2 and len(tokens) == 15
    assert all(call["lang"] == "fra" for call in calls)
    assert calls[1]["timeout"] <= calls[0]["timeout"]


def test_optional_fallback_timeout_keeps_completed_empty_reading(monkeypatch):
    calls = []
    def recognize(*args, **kwargs):
        calls.append(1)
        if len(calls) > 1:
            raise RuntimeError("timeout")
        return {"text": [], "conf": []}
    monkeypatch.setattr("app.processing.ocr.pytesseract.image_to_data", recognize)
    assert read_page(Image.new("RGB", (800, 1000), "white"), 1) == ([], [])


def test_successful_primary_ocr_is_preserved_without_filtering_again(monkeypatch):
    calls = []
    def recognize(*args, **kwargs):
        calls.append(1)
        return {"text": ["Facture"] * 15, "conf": [90] * 15, "block_num": [1] * 15, "par_num": [1] * 15,
                "line_num": list(range(15)), "left": [5] * 15, "top": [10] * 15, "width": [20] * 15, "height": [10] * 15}
    monkeypatch.setattr("app.processing.ocr.pytesseract.image_to_data", recognize)
    read_page(Image.new("RGB", (800, 1000), "white"), 1)
    assert len(calls) == 1
