from __future__ import annotations

import re
from datetime import date

from ..schemas import DocumentOut

# Documents are scanned German paperwork: parse DD.MM.YYYY dates and
# 1.234,56 EUR amounts from the page text.
DATE_RE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
AMOUNT_RE = re.compile(
    r"(?:EUR\s*)?(\d{1,3}(?:\.\d{3})*,\d{2})\s*(?:€|EUR)", re.IGNORECASE
)


# Names Windows refuses as file or folder names, with or without extension.
RESERVED_NAMES = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.IGNORECASE)


def _clean(value: str) -> str:
    value = value.replace("–", "-").replace("—", "-")
    value = re.sub(r'[<>:"/\\|?*]', "-", value)
    # Control characters, plus zero-width and bidi override characters that
    # could disguise a file name.
    value = re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", "", value)
    return re.sub(r"\s+", " ", value).strip(" .")


def safe_name(value: str, max_len: int = 90) -> str:
    name = _clean(value)[:max_len].strip(" .-") or "Unknown"
    return f"_{name}" if RESERVED_NAMES.match(name) else name


def filename_name(value: str, max_len: int = 60) -> str:
    return safe_name(value, max_len).replace(" ", "-")


def year_for(document_date: str) -> str:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", document_date or ""):
        return document_date[:4]
    return "Unknown"


def build_filename(doc: DocumentOut) -> str:
    date_part = filename_name(doc.document_date or "Undated", 10)
    parts = [
        date_part,
        filename_name(doc.correspondent or "Unknown"),
        filename_name(doc.document_type or "Document"),
        filename_name(doc.title or f"Page-{doc.page_start}", 80),
    ]
    base = "_".join(part for part in parts if part)
    return base[:150].strip(" .-") + ".pdf"


def guess_metadata(text: str, page: int) -> dict[str, str]:
    normalized = " ".join(text.split())
    title = ""
    for line in text.splitlines():
        candidate = line.strip()
        if len(candidate) >= 3:
            title = candidate[:100]
            break
    if not title:
        title = f"Page {page}"

    document_date = ""
    match = DATE_RE.search(normalized)
    if match:
        day, month, year = match.groups()
        try:
            document_date = date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            document_date = ""

    amount = ""
    match = AMOUNT_RE.search(normalized)
    if match:
        amount = match.group(1).replace(".", "").replace(",", ".")

    return {
        "title": title,
        "document_date": document_date,
        "amount": amount,
    }


def build_txt(doc: DocumentOut, filename: str) -> str:
    tags = ", ".join(doc.tags)
    return f"""# Paperless-ngx – metadata suggestion

## File
{filename}

## Paperless fields
Title: {doc.title}
Created: {doc.document_date or "–"}
Correspondent: {doc.correspondent or "–"}
Document type: {doc.document_type or "–"}
Tags: {tags or "–"}
Storage path: {doc.storage_path or "–"}

## Custom fields
File reference: {doc.reference or "–"}
Receipt number: {doc.receipt_number or "–"}
Amount: {doc.amount or "–"}
Due date: {doc.due_date or "–"}
Payment status: {doc.payment_status or "–"}
Sphere: {doc.sphere or "–"}
Business branch: {doc.branch or "–"}
Completeness: {doc.completeness or "–"}
Document ID: {doc.id}
Review status: {doc.review_status}

## Summary
{doc.summary or "–"}

## Notes
{doc.notes or "–"}
"""
