from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from ..database import db, now_iso
from ..records import document_from_row
from ..schemas import DocumentOut, DocumentUpdate

router = APIRouter(prefix="/api/documents", tags=["documents"])


def _row(document_id: str):
    with db() as conn:
        return conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()


@router.patch("/{document_id}", response_model=DocumentOut)
def update_document(document_id: str, payload: DocumentUpdate) -> DocumentOut:
    row = _row(document_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    updates = payload.model_dump(exclude_unset=True)
    if row["push_status"] == "pushing" and updates:
        raise HTTPException(
            status_code=409,
            detail="This document is being sent to Paperless right now. Try again when it is done.",
        )
    if "page_start" in updates or "page_end" in updates:
        with db() as conn:
            job = conn.execute(
                "SELECT page_count FROM jobs WHERE id = ?", (row["job_id"],)
            ).fetchone()
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found.")
        start = int(updates.get("page_start", row["page_start"]))
        end = int(updates.get("page_end", row["page_end"]))
        if start < 1 or end < start or end > int(job["page_count"]):
            raise HTTPException(status_code=400, detail="Invalid page range.")
        updates["page_start"] = start
        updates["page_end"] = end

    if "tags" in updates:
        updates["tags"] = json.dumps(updates["tags"], ensure_ascii=False)

    if not updates:
        return document_from_row(row)

    fields = [f"{name} = ?" for name in updates]
    values = list(updates.values())
    fields.append("updated_at = ?")
    values.append(now_iso())
    values.append(document_id)
    with db() as conn:
        conn.execute(
            f"UPDATE documents SET {', '.join(fields)} WHERE id = ?",
            values,
        )
        updated = conn.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
    return document_from_row(updated)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: str) -> None:
    row = _row(document_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    if row["push_status"] == "pushing":
        raise HTTPException(status_code=409, detail="This document is being sent right now.")
    with db() as conn:
        conn.execute("DELETE FROM documents WHERE id = ?", (document_id,))
