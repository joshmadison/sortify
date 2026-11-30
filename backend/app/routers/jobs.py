from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from .. import config
from ..database import db, now_iso
from ..records import document_from_row, job_from_row, job_summary_from_row
from ..schemas import JobOut, JobSummary, PushReport, PushRequest
from ..services.exporter import export_job_zip
from ..services.paperless_push import push_job
from ..services.pdf_tools import count_pages
from ..services.processor import process_job
from ..settings_service import get_paperless_config

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _job_row(job_id: str):
    with db() as conn:
        return conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()


def _documents(job_id: str):
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM documents WHERE job_id = ? ORDER BY page_start, id",
            (job_id,),
        ).fetchall()
    return [document_from_row(row) for row in rows]


def _job_out(job_id: str) -> JobOut:
    row = _job_row(job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job_from_row(row, _documents(job_id))


@router.post("", response_model=JobOut, status_code=201)
async def create_job(
    background: BackgroundTasks,
    file: UploadFile = File(...),
) -> JobOut:
    filename = Path(file.filename or "upload.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")

    job_id = uuid.uuid4().hex
    job_dir = config.JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=False)
    target = job_dir / "original.pdf"

    size = 0
    try:
        with target.open("wb") as handle:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > config.MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"PDF is larger than {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
                    )
                handle.write(chunk)
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}") from exc
    finally:
        await file.close()

    try:
        pages = count_pages(target)
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=f"PDF could not be read: {exc}") from exc
    if pages < 1:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="The PDF has no pages.")
    if pages > config.MAX_PAGES:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail=f"The PDF has {pages} pages; the limit is {config.MAX_PAGES}.",
        )

    timestamp = now_iso()
    with db() as conn:
        conn.execute(
            """
            INSERT INTO jobs (id, filename, stored_path, status, stage, progress,
                              page_count, created_at, updated_at)
            VALUES (?, ?, ?, 'queued', 'Waiting to be processed', 0, ?, ?, ?)
            """,
            (job_id, filename, str(target), pages, timestamp, timestamp),
        )

    background.add_task(process_job, job_id)
    return _job_out(job_id)


@router.get("", response_model=list[JobSummary])
def list_jobs() -> list[JobSummary]:
    with db() as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    return [job_summary_from_row(row) for row in rows]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str) -> JobOut:
    return _job_out(job_id)


@router.delete("/{job_id}", status_code=204)
def delete_job(job_id: str) -> None:
    row = _job_row(job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if row["status"] == "pushing":
        raise HTTPException(status_code=409, detail="This upload is being sent right now.")
    shutil.rmtree(Path(row["stored_path"]).parent, ignore_errors=True)
    with db() as conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))


@router.get("/{job_id}/pages/{page}")
def get_page_image(job_id: str, page: int) -> FileResponse:
    row = _job_row(job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if page < 1 or page > int(row["page_count"]):
        raise HTTPException(status_code=404, detail="Page not found.")
    path = Path(row["stored_path"]).parent / "pages" / f"page-{page:04d}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Page image not rendered yet.")
    return FileResponse(path, media_type="image/png")


@router.get("/{job_id}/export")
def export_job(job_id: str) -> FileResponse:
    row = _job_row(job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    documents = _documents(job_id)
    if not documents:
        raise HTTPException(status_code=400, detail="No documents to export.")
    # A fresh file per request, deleted after sending, so two parallel
    # downloads never overwrite each other.
    target = Path(row["stored_path"]).parent / f"export-{uuid.uuid4().hex}.zip"
    try:
        export_job_zip(job_id, Path(row["stored_path"]), documents, target)
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Export failed: {exc}") from exc
    return FileResponse(
        target,
        media_type="application/zip",
        filename=f"sortify-{job_id[:8]}.zip",
        background=BackgroundTask(target.unlink, missing_ok=True),
    )


@router.post("/{job_id}/approve-all", response_model=JobOut)
def approve_all(job_id: str) -> JobOut:
    if _job_row(job_id) is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    with db() as conn:
        conn.execute(
            "UPDATE documents SET review_status = 'approved', updated_at = ? "
            "WHERE job_id = ? AND review_status = 'proposed'",
            (now_iso(), job_id),
        )
    return _job_out(job_id)


@router.post("/{job_id}/push", response_model=PushReport)
async def push(job_id: str, request: PushRequest, background: BackgroundTasks) -> PushReport:
    row = _job_row(job_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if row["status"] == "pushing":
        raise HTTPException(status_code=409, detail="This upload is already being sent.")
    with db() as conn:
        approved = conn.execute(
            "SELECT COUNT(*) AS count FROM documents "
            "WHERE job_id = ? AND review_status = 'approved' "
            "AND push_status IN ('not_pushed', 'failed')",
            (job_id,),
        ).fetchone()["count"]
    if not approved:
        raise HTTPException(
            status_code=400,
            detail="No approved documents left to send (already sent documents are skipped).",
        )
    cfg = get_paperless_config()
    if not cfg["url"] or not cfg["token"]:
        raise HTTPException(
            status_code=400,
            detail="Paperless URL or token missing. Save them in Settings first.",
        )
    if request.dry_run:
        return await push_job(job_id, dry_run=True)
    # Mark the job as busy before answering, so a second click or tab gets a
    # 409 instead of starting a parallel push.
    with db() as conn:
        claimed = conn.execute(
            "UPDATE jobs SET status = 'pushing', stage = 'Sending to Paperless', "
            "progress = 0, updated_at = ? WHERE id = ? AND status != 'pushing'",
            (now_iso(), job_id),
        ).rowcount
    if not claimed:
        raise HTTPException(status_code=409, detail="This upload is already being sent.")
    background.add_task(push_job, job_id, False)
    return PushReport(
        ok=True,
        dry_run=False,
        documents=[],
    )
