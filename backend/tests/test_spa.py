from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SORTIFY_DATA_DIR", tempfile.mkdtemp(prefix="sortify-test-"))

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import SPAStaticFiles


class SPAFallbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        (root / "index.html").write_text("<div id=root></div>", encoding="utf-8")
        (root / "assets").mkdir()
        (root / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
        app = FastAPI()
        app.mount("/", SPAStaticFiles(directory=root, html=True), name="frontend")
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_client_route_returns_app_shell(self) -> None:
        for path in ("/settings", "/jobs/abc123", "/info"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn("id=root", response.text)

    def test_static_asset_is_served(self) -> None:
        response = self.client.get("/assets/app.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("console.log", response.text)

    def test_unknown_api_path_stays_404(self) -> None:
        self.assertEqual(self.client.get("/api/nope").status_code, 404)


if __name__ == "__main__":
    unittest.main()
