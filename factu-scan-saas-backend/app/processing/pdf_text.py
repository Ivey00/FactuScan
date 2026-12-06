"""Use a trustworthy embedded PDF text layer, retaining spatial evidence."""
from app.processing.documents import PDF_LOCK
from app.processing.layout import visual_lines
import pypdfium2 as pdfium


def reliable_pdf_pages(path) -> dict[int, tuple[list[dict], list[dict]]]:
    pages = {}
    with PDF_LOCK, pdfium.PdfDocument(path) as pdf:
        for index in range(len(pdf)):
            page = pdf[index]
            textpage = page.get_textpage()
            try:
                text = textpage.get_text_range()
                count = textpage.count_chars()
                # Sparse headers / corrupt fonts are not evidence for the full invoice.
                words = text.split()
                width, height = page.get_size()
                image_area = 0
                for obj in page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE]):
                    left, bottom, right, top = obj.get_bounds()
                    image_area += max(0, right - left) * max(0, top - bottom)
                if (sum(char.isalnum() for char in text) < 60 or len(words) < 10
                        or (image_area > width * height * 0.45 and len(words) < 50)
                        or count > 100_000 or text.count("\ufffd") / max(1, len(text)) > 0.01
                        or sum(char.isprintable() or char.isspace() for char in text) / max(1, len(text)) < 0.95):
                    continue
                tokens, chars, boxes = [], [], []

                def flush():
                    if chars and boxes:
                        x, bottom = min(b[0] for b in boxes), min(b[1] for b in boxes)
                        right, top = max(b[2] for b in boxes), max(b[3] for b in boxes)
                        tokens.append({"text": "".join(chars), "confidence": 0.98, "source": "pdf_text",
                            "page": index + 1, "x": x / width, "y": (height - top) / height,
                            "width": (right - x) / width, "height": (top - bottom) / height})
                    chars.clear()
                    boxes.clear()

                for position in range(count):
                    char = textpage.get_text_range(position, 1)
                    if not char or char.isspace():
                        flush()
                        continue
                    box = textpage.get_charbox(position)
                    if box[2] <= box[0] or box[3] <= box[1]:
                        continue
                    # The text stream already contains line breaks. Tight glyph
                    # boxes put hyphens/apostrophes above the baseline; treating
                    # that as a new word would corrupt identifiers such as INV-001.
                    if boxes and box[0] - boxes[-1][2] > max(3, (box[3] - box[1]) * 0.65):
                        flush()
                    chars.append(char)
                    boxes.append(box)
                flush()
                if tokens:
                    pages[index + 1] = (visual_lines(tokens), tokens)
            finally:
                textpage.close()
                page.close()
    return pages
