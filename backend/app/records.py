from __future__ import annotations

import json
import sqlite3

from .schemas import DocumentOut, JobOut, JobSummary


def document_from_row(row: sqlite3.Row) -> DocumentOut:
    data = dict(row)
    try:
        data["tags"] = json.loads(data.get("tags") or "[]")
    except json.JSONDecodeError:
        data["tags"] = []
    return DocumentOut(**data)


def job_summary_from_row(row: sqlite3.Row) -> JobSummary:
    return JobSummary(**dict(row))


def job_from_row(row: sqlite3.Row, documents: list[DocumentOut]) -> JobOut:
    data = dict(row)
    return JobOut(**data, documents=documents)
