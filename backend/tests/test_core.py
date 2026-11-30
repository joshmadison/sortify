from __future__ import annotations

import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("SORTIFY_DATA_DIR", tempfile.mkdtemp(prefix="sortify-test-"))

import pymupdf as fitz

from app.services.exporter import export_job_zip
from app.services.metadata import build_filename, build_txt, guess_metadata
from app.services.pdf_tools import count_pages, split_pdf_bytes


def make_pdf(path: Path, pages: int = 2) -> None:
    with fitz.open() as doc:
        for index in range(pages):
            page = doc.new_page()
            page.insert_text((72, 72), f"Test page {index + 1}")
        doc.save(path)


class CoreSmokeTests(unittest.TestCase):
    def test_guess_metadata(self) -> None:
        # Scanned pages are German paperwork, so the heuristics parse German formats.
        meta = guess_metadata("Rechnung vom 05.02.2026 über 48,90 EUR", 1)
        self.assertEqual(meta["document_date"], "2026-02-05")
        self.assertEqual(meta["amount"], "48.90")

    def test_filename_is_safe(self) -> None:
        doc = SimpleNamespace(
            document_date="2026-02-05",
            correspondent="Example City / Office",
            document_type="Invoice",
            title="Notice: 2026/1",
            page_start=1,
        )
        name = build_filename(doc)  # type: ignore[arg-type]
        self.assertTrue(name.endswith(".pdf"))
        self.assertNotIn("/", name)
        self.assertNotIn(":", name)

    def test_split_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.pdf"
            make_pdf(source)
            self.assertEqual(count_pages(source), 2)

            split = split_pdf_bytes(source, 2, 2)
            with fitz.open(stream=split, filetype="pdf") as part:
                self.assertEqual(part.page_count, 1)

            doc = SimpleNamespace(
                id="doc-1",
                page_start=1,
                page_end=2,
                title="Test document",
                correspondent="Example Ltd",
                document_type="Invoice",
                document_date="2026-02-05",
                amount="48.90",
                due_date="2026-03-31",
                tags=["Source/Test"],
                summary="Test",
                notes="",
                storage_path="Annual records",
                reference="",
                receipt_number="",
                sphere="",
                branch="",
                payment_status="",
                completeness="",
                review_status="approved",
            )
            target = root / "export.zip"
            export_job_zip("job-1", source, [doc], target)  # type: ignore[list-item]
            self.assertTrue(target.exists())
            with zipfile.ZipFile(target) as archive:
                names = archive.namelist()
                self.assertTrue(any(name.endswith(".pdf") for name in names))
                self.assertTrue(any(name.endswith(".txt") for name in names))
                txt_name = next(name for name in names if name.endswith(".txt"))
                self.assertIn("Paperless-ngx", archive.read(txt_name).decode("utf-8"))
            self.assertIn("Paperless-ngx", build_txt(doc, "x.pdf"))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
