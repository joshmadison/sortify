"""Tests for the approval boundary and dry-run semantics of the Paperless push.

The Paperless client is replaced by a recorder, so these tests check what
Sortify *would* send, not the HTTP format (that is test_interfaces.py).
"""
from __future__ import annotations

import os
import tempfile
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SORTIFY_DATA_DIR", tempfile.mkdtemp(prefix="sortify-test-"))

import pymupdf
from fastapi.testclient import TestClient

from app import config
from app.database import db, init_db, now_iso
from app.main import app
from app.services import paperless_push

PAPERLESS_CFG = {
    "url": "http://paperless.test",
    "token": "test-token",
    "create_missing": False,
    "default_tags": [],
}


class RecordingClient:
    """Stands in for PaperlessClient and records every upload."""

    posted: list[str] = []
    fail_resolve = False

    def __init__(self, *args, **kwargs) -> None:
        pass

    async def missing_permissions(self, create_missing=None):
        return []

    async def resolve(self, doc, create_missing=None):
        if RecordingClient.fail_resolve:
            raise ConnectionError("Paperless is unreachable")
        return SimpleNamespace(missing=[], warnings=[])

    async def post_document(self, pdf_bytes, filename, resolved):
        RecordingClient.posted.append(filename)
        return "task-1"

    async def poll_task(self, task_id):
        return "SUCCESS", "101", ""


def make_job(statuses: list[str]) -> str:
    """Create a job with one single-page document per review status."""
    init_db()
    job_id = uuid.uuid4().hex
    job_dir = config.JOBS_DIR / job_id
    job_dir.mkdir(parents=True)
    pdf = job_dir / "original.pdf"
    with pymupdf.open() as doc:
        for index in range(len(statuses)):
            doc.new_page().insert_text((72, 72), f"Test page {index + 1}")
        doc.save(pdf)
    stamp = now_iso()
    with db() as conn:
        conn.execute(
            "INSERT INTO jobs (id, filename, stored_path, status, page_count, created_at, updated_at) "
            "VALUES (?, 'test.pdf', ?, 'review', ?, ?, ?)",
            (job_id, str(pdf), len(statuses), stamp, stamp),
        )
        for page, status in enumerate(statuses, start=1):
            conn.execute(
                "INSERT INTO documents (id, job_id, page_start, page_end, title, review_status, "
                "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (f"{job_id}-{page}", job_id, page, page, f"Doc {status}", status, stamp, stamp),
            )
    return job_id


def push_states(job_id: str) -> dict[str, tuple[str, str]]:
    with db() as conn:
        rows = conn.execute(
            "SELECT review_status, push_status, error FROM documents WHERE job_id = ?",
            (job_id,),
        ).fetchall()
    return {row["review_status"]: (row["push_status"], row["error"]) for row in rows}


@patch.object(paperless_push, "PaperlessClient", RecordingClient)
@patch.object(paperless_push, "get_paperless_config", lambda: dict(PAPERLESS_CFG))
class ApprovalBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        RecordingClient.posted = []
        RecordingClient.fail_resolve = False

    async def test_only_approved_documents_are_sent(self) -> None:
        job_id = make_job(["proposed", "approved", "rejected"])
        report = await paperless_push.push_job(job_id, dry_run=False)
        self.assertTrue(report.ok)
        self.assertEqual(len(RecordingClient.posted), 1)
        self.assertIn("Doc-approved", RecordingClient.posted[0])
        states = push_states(job_id)
        self.assertEqual(states["approved"][0], "pushed")
        self.assertEqual(states["proposed"][0], "not_pushed")
        self.assertEqual(states["rejected"][0], "not_pushed")

    async def test_sent_documents_are_not_sent_twice(self) -> None:
        job_id = make_job(["approved"])
        await paperless_push.push_job(job_id, dry_run=False)
        report = await paperless_push.push_job(job_id, dry_run=False)
        self.assertFalse(report.ok)
        self.assertEqual(len(RecordingClient.posted), 1)

    async def test_dry_run_sends_nothing(self) -> None:
        job_id = make_job(["approved"])
        report = await paperless_push.push_job(job_id, dry_run=True)
        self.assertTrue(report.ok)
        self.assertEqual(RecordingClient.posted, [])
        self.assertEqual(push_states(job_id)["approved"], ("not_pushed", ""))

    async def test_failing_dry_run_does_not_change_state(self) -> None:
        RecordingClient.fail_resolve = True
        job_id = make_job(["approved"])
        report = await paperless_push.push_job(job_id, dry_run=True)
        self.assertFalse(report.ok)
        self.assertEqual(push_states(job_id)["approved"], ("not_pushed", ""))


@patch.object(paperless_push, "get_paperless_config", lambda: dict(PAPERLESS_CFG))
class PushRaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejected_during_push_is_not_sent(self) -> None:
        job_id = make_job(["approved", "approved"])

        class RejectSecondWhileSending(RecordingClient):
            async def post_document(self, pdf_bytes, filename, resolved):
                # The user rejects document 2 while document 1 is uploading.
                with db() as conn:
                    conn.execute(
                        "UPDATE documents SET review_status = 'rejected' WHERE id = ?",
                        (f"{job_id}-2",),
                    )
                return await super().post_document(pdf_bytes, filename, resolved)

        RecordingClient.posted = []
        RecordingClient.fail_resolve = False
        with patch.object(paperless_push, "PaperlessClient", RejectSecondWhileSending):
            await paperless_push.push_job(job_id, dry_run=False)
        self.assertEqual(len(RecordingClient.posted), 1)
        with db() as conn:
            second = conn.execute(
                "SELECT push_status FROM documents WHERE id = ?", (f"{job_id}-2",)
            ).fetchone()
        self.assertEqual(second["push_status"], "not_pushed")

    async def test_parallel_pushes_send_each_document_once(self) -> None:
        import asyncio

        job_id = make_job(["approved", "approved", "approved"])
        RecordingClient.posted = []
        RecordingClient.fail_resolve = False
        with patch.object(paperless_push, "PaperlessClient", RecordingClient):
            await asyncio.gather(
                paperless_push.push_job(job_id, dry_run=False),
                paperless_push.push_job(job_id, dry_run=False),
            )
        self.assertEqual(len(RecordingClient.posted), 3)


@patch.object(paperless_push, "get_paperless_config", lambda: dict(PAPERLESS_CFG))
class StuckPushTests(unittest.IsolatedAsyncioTestCase):
    def job_state(self, job_id: str) -> str:
        with db() as conn:
            return conn.execute("SELECT status FROM jobs WHERE id = ?", (job_id,)).fetchone()[0]

    async def test_cancelled_push_is_released(self) -> None:
        import asyncio

        job_id = make_job(["approved"])

        class Hangs(RecordingClient):
            async def post_document(self, pdf_bytes, filename, resolved):
                await asyncio.sleep(3600)

        with patch.object(paperless_push, "PaperlessClient", Hangs):
            task = asyncio.create_task(paperless_push.push_job(job_id, dry_run=False))
            await asyncio.sleep(0.05)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual(self.job_state(job_id), "push_failed")
        self.assertEqual(push_states(job_id)["approved"][0], "failed")

    def test_startup_releases_pushes_cut_off_by_a_restart(self) -> None:
        job_id = make_job(["approved"])
        with db() as conn:
            conn.execute("UPDATE jobs SET status = 'pushing' WHERE id = ?", (job_id,))
            conn.execute("UPDATE documents SET push_status = 'pushing' WHERE job_id = ?", (job_id,))
        paperless_push.release_stuck_pushes()
        self.assertEqual(self.job_state(job_id), "push_failed")
        state, error = push_states(job_id)["approved"]
        self.assertEqual(state, "failed")
        self.assertIn("Check Paperless", error)

    async def test_nothing_sent_returns_job_to_review(self) -> None:
        job_id = make_job(["approved"])

        with db() as conn:
            conn.execute("UPDATE documents SET review_status = 'rejected' WHERE job_id = ?", (job_id,))
        # Simulate the push endpoint having already claimed the job.
        with db() as conn:
            conn.execute("UPDATE jobs SET status = 'pushing' WHERE id = ?", (job_id,))
        with patch.object(paperless_push, "PaperlessClient", RecordingClient):
            await paperless_push.push_job(job_id, dry_run=False)
        self.assertEqual(self.job_state(job_id), "review")


@patch.object(paperless_push, "get_paperless_config", lambda: dict(PAPERLESS_CFG))
class PermissionCheckTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_permission_stops_before_any_upload(self) -> None:
        job_id = make_job(["approved"])

        class NoTaskView(RecordingClient):
            async def missing_permissions(self, create_missing=None):
                return ["PaperlessTask: View"]

        RecordingClient.posted = []
        with patch.object(paperless_push, "PaperlessClient", NoTaskView):
            report = await paperless_push.push_job(job_id, dry_run=False)
            dry = await paperless_push.push_job(job_id, dry_run=True)
        self.assertFalse(report.ok)
        self.assertIn("PaperlessTask: View", report.documents[0].message)
        self.assertFalse(dry.ok)
        self.assertEqual(RecordingClient.posted, [])
        self.assertEqual(push_states(job_id)["approved"], ("not_pushed", ""))
        with db() as conn:
            status = conn.execute("SELECT status FROM jobs WHERE id = ?", (job_id,)).fetchone()[0]
        self.assertEqual(status, "review")


class PushEndpointTests(unittest.TestCase):
    def test_push_without_approved_documents_is_refused(self) -> None:
        job_id = make_job(["proposed", "rejected"])
        with patch.object(paperless_push, "PaperlessClient", RecordingClient):
            RecordingClient.posted = []
            client = TestClient(app, base_url="http://127.0.0.1")
            response = client.post(f"/api/jobs/{job_id}/push", json={"dry_run": False})
        self.assertEqual(response.status_code, 400)
        self.assertIn("No approved documents", response.json()["detail"])
        self.assertEqual(RecordingClient.posted, [])

    def test_job_cannot_be_deleted_while_sending(self) -> None:
        job_id = make_job(["approved"])
        with db() as conn:
            conn.execute("UPDATE jobs SET status = 'pushing' WHERE id = ?", (job_id,))
        client = TestClient(app, base_url="http://127.0.0.1")
        self.assertEqual(client.delete(f"/api/jobs/{job_id}").status_code, 409)
        self.assertEqual(client.post(f"/api/jobs/{job_id}/push", json={"dry_run": False}).status_code, 409)


if __name__ == "__main__":
    unittest.main()
