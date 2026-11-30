from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

from ..database import db, now_iso
from .ai import propose_documents
from .pdf_tools import extract_pages


def _set_job(
    job_id: str,
    *,
    status: str | None = None,
    stage: str | None = None,
    progress: int | None = None,
    page_count: int | None = None,
    warning: str | None = None,
    error: str | None = None,
) -> None:
    fields: list[str] = []
    values: list[object] = []
    for name, value in (
        ("status", status),
        ("stage", stage),
        ("progress", progress),
        ("page_count", page_count),
        ("warning", warning),
        ("error", error),
    ):
        if value is not None:
            fields.append(f"{name} = ?")
            values.append(value)
    fields.append("updated_at = ?")
    values.append(now_iso())
    values.append(job_id)
    with db() as conn:
        conn.execute(
            f"UPDATE jobs SET {', '.join(fields)} WHERE id = ?",
            values,
        )


async def process_job(job_id: str) -> None:
    with db() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if job is None:
        return

    source = Path(job["stored_path"])
    pages_dir = source.parent / "pages"
    try:
        _set_job(job_id, status="processing", stage="Reading pages", progress=1)

        def progress(page: int, total: int) -> None:
            percent = 5 + int((page / max(total, 1)) * 55)
            _set_job(
                job_id,
                stage=f"Page {page} of {total}",
                progress=min(percent, 60),
            )

        pages, page_warnings = await asyncio.to_thread(
            extract_pages, source, pages_dir, progress
        )
        if not pages:
            raise ValueError("The PDF has no readable pages.")

        _set_job(
            job_id,
            stage="Suggesting documents and metadata",
            progress=65,
            page_count=len(pages),
        )
        proposals, ai_warning = await propose_documents(pages)

        with db() as conn:
            conn.execute("DELETE FROM documents WHERE job_id = ?", (job_id,))
            timestamp = now_iso()
            for proposal in proposals:
                conn.execute(
                    """
                    INSERT INTO documents (
                        id, job_id, page_start, page_end, title, correspondent,
                        document_type, document_date, amount, due_date, tags,
                        summary, notes, storage_path, reference, receipt_number,
                        sphere, branch, payment_status, completeness, confidence,
                        review_status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                              ?, ?, ?, 'proposed', ?, ?)
                    """,
                    (
                        uuid.uuid4().hex,
                        job_id,
                        proposal["page_start"],
                        proposal["page_end"],
                        proposal["title"],
                        proposal["correspondent"],
                        proposal["document_type"],
                        proposal["document_date"],
                        proposal["amount"],
                        proposal["due_date"],
                        json.dumps(proposal["tags"], ensure_ascii=False),
                        proposal["summary"],
                        proposal["notes"],
                        proposal["storage_path"],
                        proposal["reference"],
                        proposal["receipt_number"],
                        proposal["sphere"],
                        proposal["branch"],
                        proposal["payment_status"],
                        proposal["completeness"],
                        proposal["confidence"],
                        timestamp,
                        timestamp,
                    ),
                )

        warnings = [*page_warnings]
        if ai_warning:
            warnings.append(ai_warning)
        _set_job(
            job_id,
            status="review",
            stage="Ready for review",
            progress=100,
            page_count=len(pages),
            warning=" ".join(warnings),
            error="",
        )
    except Exception as exc:
        _set_job(
            job_id,
            status="failed",
            stage="Failed",
            error=str(exc),
        )
