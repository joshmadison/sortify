from __future__ import annotations

import io
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz
import pytesseract
from PIL import Image

from .. import config


@dataclass
class PageData:
    page: int
    text: str
    thumbnail: str
    ocr_used: bool


def count_pages(pdf_path: Path) -> int:
    with fitz.open(pdf_path) as doc:
        return doc.page_count


# Longest side of any rendered image. Keeps a crafted PDF with a huge page
# size from allocating gigabytes of memory (A4 at 200 dpi is ~2340 px).
MAX_RENDER_PX = 5000


def _render(page: fitz.Page, dpi: int) -> fitz.Pixmap:
    longest = max(page.rect.width, page.rect.height, 1)
    zoom = min(dpi / 72, MAX_RENDER_PX / longest)
    return page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csRGB)


def _ocr_page(page: fitz.Page) -> str:
    pix = _render(page, 200)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    for lang in (config.OCR_LANG, "eng"):
        try:
            return pytesseract.image_to_string(image, lang=lang).strip()
        except Exception:
            continue
    return ""


def extract_pages(
    pdf_path: Path,
    pages_dir: Path,
    progress_cb: Callable[[int, int], None] | None = None,
) -> tuple[list[PageData], list[str]]:
    pages_dir.mkdir(parents=True, exist_ok=True)
    pages: list[PageData] = []
    warnings: list[str] = []

    with fitz.open(pdf_path) as doc:
        total = doc.page_count
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            ocr_used = False
            if len(text) < 40:
                ocr_text = _ocr_page(page)
                ocr_used = True
                # Keep the short text layer if OCR yields nothing better.
                text = ocr_text if len(ocr_text) > len(text) else text
                if not text:
                    warnings.append(
                        f"Page {index}: no text could be extracted (OCR failed)."
                    )

            thumb_path = pages_dir / f"page-{index:04d}.png"
            thumb = _render(page, 90)
            thumb.save(thumb_path)

            pages.append(
                PageData(
                    page=index,
                    text=text,
                    thumbnail=str(thumb_path),
                    ocr_used=ocr_used,
                )
            )
            if progress_cb:
                progress_cb(index, total)

    return pages, warnings


def split_pdf_bytes(pdf_path: Path, page_start: int, page_end: int) -> bytes:
    with fitz.open(pdf_path) as source:
        if page_start < 1 or page_end < page_start or page_end > source.page_count:
            raise ValueError(
                f"Invalid page range {page_start}-{page_end} "
                f"for {source.page_count} pages."
            )
        with fitz.open() as target:
            target.insert_pdf(source, from_page=page_start - 1, to_page=page_end - 1)
            return target.tobytes(garbage=4, deflate=True)
