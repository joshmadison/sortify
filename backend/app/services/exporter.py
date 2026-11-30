from __future__ import annotations

import zipfile
from pathlib import Path

from ..schemas import DocumentOut
from .metadata import build_filename, build_txt, safe_name, year_for
from .pdf_tools import split_pdf_bytes


def export_job_zip(
    job_id: str,
    source_pdf: Path,
    documents: list[DocumentOut],
    target: Path,
) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()

    used: set[str] = set()
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for doc in sorted(documents, key=lambda item: (item.page_start, item.id)):
            filename = build_filename(doc)
            folder = f"{year_for(doc.document_date)}/{safe_name(doc.correspondent or 'Unknown')}"
            archive_name = f"{folder}/{filename}"
            # Compare case-insensitively: Windows and macOS would otherwise
            # overwrite "Invoice.pdf" with "invoice.pdf" when unpacking.
            if archive_name.casefold() in used:
                stem = filename[:-4]
                counter = 2
                while archive_name.casefold() in used:
                    archive_name = f"{folder}/{stem}-{counter}.pdf"
                    counter += 1
            used.add(archive_name.casefold())

            pdf_bytes = split_pdf_bytes(source_pdf, doc.page_start, doc.page_end)
            archive.writestr(archive_name, pdf_bytes)
            archive.writestr(
                archive_name[:-4] + ".txt",
                build_txt(doc, Path(archive_name).name),
            )

        archive.writestr(
            "README.txt",
            "\n".join(
                [
                    "Sortify – export",
                    "",
                    f"Job: {job_id}",
                    f"Documents: {len(documents)}",
                    "",
                    "Every PDF has a TXT file of the same name with the",
                    "suggested Paperless-ngx metadata.",
                ]
            ),
        )
    return target
