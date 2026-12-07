import io
import warnings
from contextlib import closing
from dataclasses import dataclass
from threading import RLock

from PIL import Image, UnidentifiedImageError
import pypdfium2 as pdfium

from app.core.config import get_settings
from app.core.errors import DomainError

MAX_PIXELS = 25_000_000
PDF_LOCK = RLock()  # PDFium must not be called concurrently by API worker threads.
FORMATS = {"PNG": ("image/png", "png"), "JPEG": ("image/jpeg", "jpg"),
           "TIFF": ("image/tiff", "tiff")}


@dataclass
class DocumentInfo:
    mime: str
    extension: str
    pages: int


def inspect_document(data: bytes, supplied_mime: str | None) -> DocumentInfo:
    settings = get_settings()
    if not data:
        raise DomainError(422, "empty_file", "Le fichier est vide.")
    try:
        if data.startswith(b"%PDF-"):
            with PDF_LOCK, pdfium.PdfDocument(data) as pdf:
                count = len(pdf)
                if count > settings.max_document_pages:
                    raise DomainError(413, "page_limit", "Trop de pages dans le document.")
                for page in pdf:
                    with closing(page):
                        width, height = page.get_size()
                        if not 0 < width <= 14400 or not 0 < height <= 14400:
                            raise ValueError("Invalid PDF page size")
            info = DocumentInfo("application/pdf", "pdf", count)
        else:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(io.BytesIO(data)) as image:
                    if image.format not in FORMATS:
                        raise ValueError("Unsupported image")
                    count = getattr(image, "n_frames", 1)
                    if count > settings.max_document_pages:
                        raise DomainError(413, "page_limit", "Trop de pages dans le document.")
                    for frame in range(count):
                        image.seek(frame)
                        if image.width * image.height > settings.max_image_pixels:
                            raise DomainError(413, "image_resolution", "La résolution de l’image dépasse la capacité de ce déploiement. Réduisez sa résolution avant de la déposer.")
                        image.load()
                    mime, extension = FORMATS[image.format]
                    info = DocumentInfo(mime, extension, count)
    except DomainError:
        raise
    except (ValueError, OSError, UnidentifiedImageError, pdfium.PdfiumError,
            Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise DomainError(422, "invalid_document", "Document illisible, protégé ou non pris en charge (PDF, PNG, JPEG, TIFF).") from None
    if not 1 <= info.pages <= settings.max_document_pages:
        raise DomainError(413, "page_limit", f"Maximum {settings.max_document_pages} pages par document.")
    if supplied_mime not in {None, "application/octet-stream", info.mime}:
        raise DomainError(422, "mime_mismatch", "Le contenu du fichier ne correspond pas à son type annoncé.")
    return info


def document_images(path, mime: str, page_numbers: set[int] | None = None):
    if mime == "application/pdf":
        with PDF_LOCK:
            pdf = pdfium.PdfDocument(path)
            count = len(pdf)
        try:
            for index in range(count):
                if page_numbers is not None and index + 1 not in page_numbers:
                    continue
                with PDF_LOCK, closing(pdf[index]) as page:
                    width, height = page.get_size()
                    scale = min(3, (get_settings().ocr_max_pixels / (width * height)) ** 0.5)
                    with closing(page.render(scale=scale)) as bitmap:
                        image = bitmap.to_pil().convert("RGB")
                yield image  # Release the PDFium lock before slow OCR work.
        finally:
            with PDF_LOCK:
                pdf.close()
    else:
        with Image.open(path) as image:
            for index in range(getattr(image, "n_frames", 1)):
                if page_numbers is not None and index + 1 not in page_numbers:
                    continue
                image.seek(index)
                yield image.convert("RGB")
