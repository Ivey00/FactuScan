from collections import defaultdict

import time
import pytesseract
from PIL import Image, ImageOps
from pytesseract import Output

from app.core.config import get_settings
from app.processing.layout import split_columns
from app.processing.preprocessing import fallback_images, prepare_grayscale, primary_image


def decode_tokens(data, shape, page):
    grouped = defaultdict(list)
    tokens = []
    height, width = shape
    for index, text in enumerate(data["text"]):
        if not text.strip() or float(data["conf"][index]) < 0:
            continue
        token = {"text": text, "confidence": max(0, min(1, float(data["conf"][index]) / 100)),
                 "page": page, "x": data["left"][index] / width, "y": data["top"][index] / height,
                 "width": data["width"][index] / width, "height": data["height"][index] / height,
                 "source": "ocr"}
        tokens.append(token)
        key = (data["block_num"][index], data["par_num"][index], data["line_num"][index])
        grouped[key].append(token)
    lines = [line for group in grouped.values() for line in split_columns(group)]
    return lines, tokens


def recognition_quality(tokens):
    return sum(max(0, token["confidence"] - .4) * min(20, sum(c.isalnum() for c in token["text"]))
               for token in tokens)


def weak_reading(tokens):
    meaningful = [token for token in tokens if any(c.isalnum() for c in token["text"])]
    return (len(meaningful) < 12 or sum(token["confidence"] for token in meaningful) / max(1, len(meaningful)) < .65)


def read_page(image: Image.Image, page: int) -> tuple[list[dict], list[dict]]:
    settings = get_settings()
    pytesseract.pytesseract.tesseract_cmd = settings.tesseract_cmd
    gray = prepare_grayscale(ImageOps.exif_transpose(image))
    deadline = time.monotonic() + settings.ocr_timeout_seconds

    def recognize(pixels):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError("OCR page time budget exhausted")
        data = pytesseract.image_to_data(pixels, lang="fra", config="--psm 3", output_type=Output.DICT, timeout=remaining)
        return decode_tokens(data, gray.shape, page)

    best = recognize(primary_image(gray))
    if weak_reading(best[1]):
        for alternative in fallback_images(gray):
            try:
                result = recognize(alternative)
            except RuntimeError:
                break  # Keep the completed pass, including an empty but readable page.
            if recognition_quality(result[1]) > recognition_quality(best[1]):
                best = result
            if not weak_reading(best[1]):
                break
    # Keep one coherent OCR pass; never combine conflicting readings or boost scores.
    return best
