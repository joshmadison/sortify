"""Tests for the localhost protections: host check, cross-site requests,
secrets that must not follow a changed URL, and upload limits."""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SORTIFY_DATA_DIR", tempfile.mkdtemp(prefix="sortify-test-"))

import pymupdf
from fastapi.testclient import TestClient

from app import config, settings_service
from app.main import app
from app.schemas import AIUpdate, PaperlessUpdate
from app.services.metadata import safe_name


def local_client() -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1")


class HostAndOriginTests(unittest.TestCase):
    def test_unknown_host_is_rejected(self) -> None:
        response = TestClient(app, base_url="http://attacker.example").get("/api/jobs")
        self.assertEqual(response.status_code, 400)

    def test_local_hosts_are_allowed(self) -> None:
        for base in ("http://127.0.0.1:8080", "http://localhost:8080"):
            self.assertEqual(TestClient(app, base_url=base).get("/api/health").status_code, 200)

    def test_cross_site_post_is_blocked(self) -> None:
        client = local_client()
        by_origin = client.post(
            "/api/jobs/x/approve-all", headers={"Origin": "http://attacker.example"}
        )
        self.assertEqual(by_origin.status_code, 403)
        by_fetch_meta = client.post(
            "/api/jobs/x/approve-all", headers={"Sec-Fetch-Site": "cross-site"}
        )
        self.assertEqual(by_fetch_meta.status_code, 403)

    def test_same_origin_post_passes_the_guard(self) -> None:
        response = local_client().post(
            "/api/jobs/does-not-exist/approve-all",
            headers={"Origin": "http://127.0.0.1", "Sec-Fetch-Site": "same-origin"},
        )
        self.assertEqual(response.status_code, 404)  # reached the route

    def test_oversized_upload_is_refused_before_reading(self) -> None:
        response = local_client().post(
            "/api/jobs",
            content=b"x",
            headers={
                "Content-Type": "application/pdf",
                "Content-Length": str(config.MAX_UPLOAD_BYTES + 10 * 1024 * 1024),
            },
        )
        self.assertEqual(response.status_code, 413)


class SecretFollowsUrlTests(unittest.TestCase):
    def test_ai_key_is_dropped_when_host_changes(self) -> None:
        settings_service.update_ai(AIUpdate(
            provider="openai_compatible", base_url="https://ai.one.example/v1",
            model="m", temperature=0.1, api_key="sk-test-one", system_prompt=None))
        self.assertEqual(settings_service.get_ai_config()["api_key"], "sk-test-one")
        # Same host, other settings: key stays.
        settings_service.update_ai(AIUpdate(
            provider="openai_compatible", base_url="https://ai.one.example/v1",
            model="m2", temperature=0.2, api_key="", system_prompt=None))
        self.assertEqual(settings_service.get_ai_config()["api_key"], "sk-test-one")
        # New host without a new key: key is gone.
        settings_service.update_ai(AIUpdate(
            provider="openai_compatible", base_url="https://other.example/v1",
            model="m2", temperature=0.2, api_key="", system_prompt=None))
        self.assertEqual(settings_service.get_ai_config()["api_key"], "")

    def test_paperless_token_is_dropped_when_host_changes(self) -> None:
        settings_service.update_paperless(PaperlessUpdate(
            url="http://paperless.one:8000", token="tok-one",
            create_missing=False, default_tags=[]))
        settings_service.update_paperless(PaperlessUpdate(
            url="http://other.example:8000", token="",
            create_missing=False, default_tags=[]))
        self.assertEqual(settings_service.get_paperless_config()["token"], "")


class UploadLimitTests(unittest.TestCase):
    def test_too_many_pages_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "many.pdf")
            with pymupdf.open() as doc:
                for _ in range(3):
                    doc.new_page()
                doc.save(path)
            with patch.object(config, "MAX_PAGES", 2), open(path, "rb") as handle:
                response = local_client().post(
                    "/api/jobs", files={"file": ("many.pdf", handle, "application/pdf")}
                )
        self.assertEqual(response.status_code, 400)
        self.assertIn("limit is 2", response.json()["detail"])


class FileNameTests(unittest.TestCase):
    def test_reserved_and_invisible_characters(self) -> None:
        self.assertEqual(safe_name("CON"), "_CON")
        self.assertEqual(safe_name("a‮gnp.exe"), "agnp.exe")
        self.assertNotIn("/", safe_name("../../etc/passwd"))


if __name__ == "__main__":
    unittest.main()
