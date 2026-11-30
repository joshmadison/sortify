from __future__ import annotations

import asyncio
from pathlib import Path

from ..database import db, now_iso
from ..records import document_from_row
from ..schemas import DocumentOut, PushDocumentResult, PushReport
from ..settings_service import get_paperless_config
from .metadata import build_filename
from .paperless import PaperlessClient, PaperlessError
from .pdf_tools import split_pdf_bytes


def _job_row(job_id: str):
    with db() as conn:
        return conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()


def _approved_documents(job_id: str) -> list[DocumentOut]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM documents WHERE job_id = ? AND review_status = 'approved' "
            "AND push_status IN ('not_pushed', 'failed') ORDER BY page_start",
            (job_id,),
        ).fetchall()
    return [document_from_row(row) for row in rows]


def _update_document(
    document_id: str,
    *,
    push_status: str | None = None,
    paperless_task_id: str | None = None,
    paperless_document_id: str | None = None,
    error: str | None = None,
) -> None:
    fields: list[str] = []
    values: list[object] = []
    for name, value in (
        ("push_status", push_status),
        ("paperless_task_id", paperless_task_id),
        ("paperless_document_id", paperless_document_id),
        ("error", error),
    ):
        if value is not None:
            fields.append(f"{name} = ?")
            values.append(value)
    fields.append("updated_at = ?")
    values.append(now_iso())
    values.append(document_id)
    with db() as conn:
        conn.execute(
            f"UPDATE documents SET {', '.join(fields)} WHERE id = ?",
            values,
        )


def _claim_document(document_id: str) -> DocumentOut | None:
    """Atomically mark a document as being sent and return its current state.

    Approval is checked again here, right before the upload, so a document
    that was rejected (or claimed by another push) after the push started is
    skipped. The fresh row also carries edits made since the push began.
    """
    with db() as conn:
        claimed = conn.execute(
            "UPDATE documents SET push_status = 'pushing', error = '', updated_at = ? "
            "WHERE id = ? AND review_status = 'approved' "
            "AND push_status IN ('not_pushed', 'failed')",
            (now_iso(), document_id),
        ).rowcount
        if not claimed:
            return None
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (document_id,)).fetchone()
    return document_from_row(row)


def _with_warnings(message: str, warnings: list[str]) -> str:
    return " ".join([message, *warnings]) if warnings else message


def _set_job_push_state(job_id: str, status: str, stage: str, progress: int, error: str = "") -> None:
    with db() as conn:
        conn.execute(
            "UPDATE jobs SET status = ?, stage = ?, progress = ?, error = ?, updated_at = ? "
            "WHERE id = ?",
            (status, stage, progress, error, now_iso(), job_id),
        )


async def _push_job(job_id: str, dry_run: bool = False) -> PushReport:
    job = _job_row(job_id)
    if job is None:
        return PushReport(
            ok=False,
            dry_run=dry_run,
            documents=[
                PushDocumentResult(
                    document_id="",
                    filename="",
                    ok=False,
                    message="Job not found.",
                )
            ],
        )

    documents = _approved_documents(job_id)
    if not documents:
        if not dry_run:
            _set_job_push_state(job_id, "review", "Ready for review", 0)
        return PushReport(
            ok=False,
            dry_run=dry_run,
            documents=[
                PushDocumentResult(
                    document_id="",
                    filename="",
                    ok=False,
                    message="No approved documents.",
                )
            ],
        )

    cfg = get_paperless_config()
    client = PaperlessClient(
        cfg["url"],
        cfg["token"],
        create_missing=bool(cfg["create_missing"]),
    )
    if not cfg["url"] or not cfg["token"]:
        if not dry_run:
            _set_job_push_state(job_id, "review", "Ready for review", 0)
        return PushReport(
            ok=False,
            dry_run=dry_run,
            documents=[
                PushDocumentResult(
                    document_id="",
                    filename="",
                    ok=False,
                    message="Paperless URL or token missing.",
                )
            ],
        )

    # Check permissions first, so a missing one stops the send before any
    # upload instead of failing halfway (e.g. after the file was accepted).
    missing_permissions = await client.missing_permissions()
    if missing_permissions:
        message = (
            "The Paperless user of this API token is missing permissions: "
            + "; ".join(missing_permissions)
            + ". Grant them in Paperless under Settings → Users & Groups. Nothing was sent."
        )
        if not dry_run:
            _set_job_push_state(job_id, "review", "Missing Paperless permissions", 0)
        return PushReport(
            ok=False,
            dry_run=dry_run,
            documents=[
                PushDocumentResult(document_id="", filename="", ok=False, message=message)
            ],
        )

    if not dry_run:
        _set_job_push_state(job_id, "pushing", "Sending to Paperless", 0)

    results: list[PushDocumentResult] = []
    source = Path(job["stored_path"])
    total = len(documents)
    for index, doc in enumerate(documents, start=1):
        if not dry_run:
            claimed = _claim_document(doc.id)
            if claimed is None:
                continue  # no longer approved, deleted, or sent by another push
            doc = claimed
            _set_job_push_state(
                job_id,
                "pushing",
                f"Document {index} of {total}",
                int(((index - 1) / total) * 100),
            )
        filename = ""
        try:
            tags = list(dict.fromkeys([*cfg["default_tags"], *doc.tags]))
            prepared = doc.model_copy(update={"tags": tags})
            filename = build_filename(prepared)
            pdf_bytes = split_pdf_bytes(source, doc.page_start, doc.page_end)
            resolved = await client.resolve(
                prepared,
                create_missing=False if dry_run else None,
            )
            if resolved.missing:
                if dry_run and cfg["create_missing"]:
                    message = _with_warnings(
                        "Would create missing metadata: " + "; ".join(resolved.missing),
                        resolved.warnings,
                    )
                    results.append(
                        PushDocumentResult(
                            document_id=doc.id,
                            filename=filename,
                            ok=True,
                            message=message,
                        )
                    )
                    continue
                message = "Missing metadata: " + "; ".join(resolved.missing)
                if not dry_run:
                    raise PaperlessError(message)
                results.append(
                    PushDocumentResult(
                        document_id=doc.id,
                        filename=filename,
                        ok=False,
                        message=message,
                    )
                )
                continue

            if dry_run:
                results.append(
                    PushDocumentResult(
                        document_id=doc.id,
                        filename=filename,
                        ok=True,
                        message=_with_warnings("Dry run: ready to send.", resolved.warnings),
                    )
                )
                continue

            task_id = await client.post_document(pdf_bytes, filename, resolved)
            _update_document(doc.id, paperless_task_id=task_id)
            try:
                status, document_id, error = await client.poll_task(task_id)
            except PaperlessError as exc:
                # The upload itself was accepted; only the status check failed.
                raise PaperlessError(
                    f"Uploaded to Paperless (task {task_id}), but the result could not be "
                    f"checked: {exc} Check Paperless before sending this document again."
                ) from exc
            if status == "SUCCESS":
                _update_document(
                    doc.id,
                    push_status="pushed",
                    paperless_document_id=document_id,
                    error="",
                )
                results.append(
                    PushDocumentResult(
                        document_id=doc.id,
                        filename=filename,
                        ok=True,
                        message=_with_warnings("Sent successfully.", resolved.warnings),
                        task_id=task_id,
                        paperless_document_id=document_id,
                    )
                )
            else:
                _update_document(doc.id, push_status="failed", error=error)
                results.append(
                    PushDocumentResult(
                        document_id=doc.id,
                        filename=filename,
                        ok=False,
                        message=error or status,
                        task_id=task_id,
                    )
                )
        except Exception as exc:
            # A dry run reports problems but must never change stored state.
            if not dry_run:
                _update_document(doc.id, push_status="failed", error=str(exc))
            results.append(
                PushDocumentResult(
                    document_id=doc.id,
                    filename=filename,
                    ok=False,
                    message=str(exc),
                )
            )
        await asyncio.sleep(0)

    ok = all(result.ok for result in results)
    if not dry_run and not results:
        # Every document was skipped (e.g. rejected while the push ran).
        _set_job_push_state(job_id, "review", "Nothing was sent", 0)
    elif not dry_run:
        _set_job_push_state(
            job_id,
            "pushed" if ok else "push_failed",
            "Sent to Paperless" if ok else "Sent to Paperless with errors",
            100,
        )
    return PushReport(ok=ok, dry_run=dry_run, documents=results)


INTERRUPTED = "Sending was interrupted. Check Paperless before sending again."


def release_stuck_pushes(job_id: str | None = None) -> None:
    """Mark documents and jobs left in 'pushing' as failed.

    Used after an error or cancellation of a push, and on startup for pushes
    that a restart or crash cut off. The document may or may not have reached
    Paperless, so the message asks the user to check before resending.
    """
    scope, params = ("AND job_id = ?", (job_id,)) if job_id else ("", ())
    with db() as conn:
        conn.execute(
            "UPDATE documents SET push_status = 'failed', error = ?, updated_at = ? "
            f"WHERE push_status = 'pushing' {scope}",
            (INTERRUPTED, now_iso(), *params),
        )
        job_scope = "AND id = ?" if job_id else ""
        conn.execute(
            "UPDATE jobs SET status = 'push_failed', stage = 'Sending interrupted', "
            f"error = ?, updated_at = ? WHERE status = 'pushing' {job_scope}",
            (INTERRUPTED, now_iso(), *params),
        )


async def push_job(job_id: str, dry_run: bool) -> PushReport:
    """Run a push and never leave the job or a document stuck in 'pushing'."""
    try:
        return await _push_job(job_id, dry_run)
    except BaseException:  # includes cancellation on shutdown
        if not dry_run:
            release_stuck_pushes(job_id)
        raise
