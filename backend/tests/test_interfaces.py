"""Interface tests for the Paperless-ngx and AI provider clients.

The fake servers below mirror the behaviour of the real APIs (Paperless-ngx
API v9/v10 serializers, OpenAI chat completions, Ollama /api/chat) closely
enough to catch request/response format regressions without a network.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SORTIFY_DATA_DIR", tempfile.mkdtemp(prefix="sortify-test-"))

import httpx  # noqa: E402

from app.services import ai  # noqa: E402
from app.services import paperless as pl  # noqa: E402

RealAsyncClient = httpx.AsyncClient


def mock_client(handler):
    """Patch httpx.AsyncClient in a module so it talks to `handler`."""
    transport = httpx.MockTransport(handler)
    return lambda **kwargs: RealAsyncClient(transport=transport, **kwargs)


def make_doc(**overrides):
    base = dict(
        id="doc-1",
        title="Invoice March",
        document_date="2026-02-05",
        correspondent="ACME Ltd",
        document_type="Invoice",
        storage_path="",
        tags=[],
        reference="",
        receipt_number="R-17",
        amount="1.234,50",
        due_date="2026-03-31",
        payment_status="Open",
        sphere="",
        branch="",
        completeness="",
        review_status="approved",
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class CustomFieldValueTests(unittest.TestCase):
    def test_monetary_formats(self) -> None:
        field = {"data_type": "monetary"}
        self.assertEqual(pl.convert_custom_field_value(field, "123.45"), ("EUR123.45", None))
        self.assertEqual(pl.convert_custom_field_value(field, "1.234,50"), ("EUR1234.50", None))
        self.assertEqual(pl.convert_custom_field_value(field, "usd12.5"), ("USD12.50", None))
        self.assertIsNotNone(pl.convert_custom_field_value(field, "abc")[1])

    def test_select_by_label_v7_and_legacy(self) -> None:
        v7 = {"data_type": "select", "extra_data": {"select_options": [
            {"id": "a1", "label": "Open"}, {"id": "b2", "label": "Paid"}]}}
        legacy = {"data_type": "select", "extra_data": {"select_options": ["Open", "Paid"]}}
        self.assertEqual(pl.convert_custom_field_value(v7, "paid"), ("b2", None))
        self.assertEqual(pl.convert_custom_field_value(legacy, "Paid"), (1, None))
        self.assertIsNotNone(pl.convert_custom_field_value(v7, "Unknown")[1])

    def test_other_types(self) -> None:
        self.assertEqual(pl.convert_custom_field_value({"data_type": "date"}, "2026-02-30")[0], None)
        self.assertEqual(pl.convert_custom_field_value({"data_type": "date"}, "2026-02-28"), ("2026-02-28", None))
        self.assertEqual(len(pl.convert_custom_field_value({"data_type": "string"}, "x" * 300)[0]), 128)
        self.assertEqual(pl.convert_custom_field_value({"data_type": "boolean"}, "Yes"), (True, None))
        self.assertEqual(pl.convert_custom_field_value({"data_type": "integer"}, "42"), (42, None))


class FakePaperless:
    """Minimal Paperless-ngx server speaking API v9 only (406 for v10)."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.posted: dict[str, str] = {}
        # Permission codenames of the token's user, as /api/ui_settings/ lists them.
        self.permissions = [
            "add_document", "view_paperlesstask", "view_correspondent", "add_correspondent",
            "view_documenttype", "add_documenttype", "view_tag", "add_tag",
            "view_storagepath", "add_storagepath", "view_customfield",
        ]
        self.forbidden: set[str] = set()  # paths that answer 403
        self.objects = {
            "correspondents": [{"id": 3, "name": "ACME Ltd"}],
            "document_types": [{"id": 5, "name": "Invoice"}],
            "tags": [{"id": 9, "name": "Inbox"}],
            "storage_paths": [],
        }
        self.custom_fields = [
            {"id": 11, "name": "Amount", "data_type": "monetary", "extra_data": {}},
            {"id": 12, "name": "Due date", "data_type": "date", "extra_data": {}},
            {"id": 13, "name": "Payment status", "data_type": "select",
             "extra_data": {"select_options": [{"id": "x1", "label": "Open"}]}},
        ]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("Authorization") != "Token secret":
            return httpx.Response(401, json={"detail": "Invalid token."})
        accept = request.headers.get("Accept", "")
        if "version=10" in accept:
            return httpx.Response(406, json={"detail": 'Invalid version in "Accept" header.'})
        headers = {"X-Version": "2.18.0", "X-Api-Version": "9"}
        path = request.url.path
        if path in self.forbidden:
            return httpx.Response(
                403, json={"detail": "You do not have permission to perform this action."}
            )
        if path == "/api/ui_settings/":
            return httpx.Response(200, headers=headers, json={
                "user": {"id": 2, "username": "scanner", "is_superuser": False},
                "settings": {}, "permissions": self.permissions,
            })
        if path == "/api/documents/" and request.method == "GET":
            return httpx.Response(200, headers=headers, json={"count": 7, "next": None, "results": []})
        if path == "/api/custom_fields/":
            return httpx.Response(200, headers=headers, json={"count": 3, "next": None, "results": self.custom_fields})
        kind = path.strip("/").split("/")[-1]
        if kind in self.objects and request.method == "GET":
            name = request.url.params.get("name__iexact", "")
            hits = [o for o in self.objects[kind] if o["name"].casefold() == name.casefold()]
            return httpx.Response(200, headers=headers, json={"count": len(hits), "next": None, "results": hits})
        if kind in self.objects and request.method == "POST":
            payload = json.loads(request.content)
            created = {"id": 100 + len(self.requests), **payload}
            self.objects[kind].append(created)
            return httpx.Response(201, headers=headers, json=created)
        if path == "/api/documents/post_document/":
            body = request.content.decode("latin-1")
            for name in ("title", "created", "correspondent", "document_type", "custom_fields"):
                marker = f'name="{name}"\r\n\r\n'
                if marker in body:
                    self.posted[name] = body.split(marker, 1)[1].split("\r\n--", 1)[0]
            self.posted["tags"] = str(body.count('name="tags"'))
            return httpx.Response(200, headers=headers, json="0f3c-task-uuid")
        if path == "/api/tasks/":
            # API v9: plain list, uppercase status, related_document.
            return httpx.Response(200, headers=headers, json=[{
                "task_id": "0f3c-task-uuid", "status": "SUCCESS",
                "result": "Success. New document id 321 created", "related_document": "321",
            }])
        return httpx.Response(404, json={"detail": "Not found."})


class PaperlessClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_version_fallback_and_connection_test(self) -> None:
        server = FakePaperless()
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            client = pl.PaperlessClient("http://paperless.local/", "secret")
            ok, message = await client.test()
        self.assertTrue(ok, message)
        self.assertEqual(client.api_version, "9")
        self.assertIn("API v9", message)
        self.assertIn("3/10 custom fields", message)

    async def test_resolve_post_and_poll(self) -> None:
        server = FakePaperless()
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            client = pl.PaperlessClient("http://paperless.local", "secret", create_missing=True)
            resolved = await client.resolve(make_doc(tags=["Inbox", "New tag"], storage_path="Bank"))
            self.assertEqual(resolved.correspondent_id, 3)
            self.assertEqual(resolved.document_type_id, 5)
            self.assertEqual(len(resolved.tag_ids), 2)
            self.assertIsNotNone(resolved.storage_path_id)
            self.assertEqual(
                resolved.custom_fields, {"11": "EUR1234.50", "12": "2026-03-31", "13": "x1"}
            )
            self.assertTrue(any("Receipt number" in w for w in resolved.warnings))
            task_id = await client.post_document(b"%PDF-1.4", "a.pdf", resolved)
            status, document_id, error = await client.poll_task(task_id, timeout=5)

        self.assertEqual(task_id, "0f3c-task-uuid")
        self.assertEqual((status, document_id, error), ("SUCCESS", "321", ""))
        self.assertEqual(server.posted["created"], "2026-02-05")
        self.assertEqual(server.posted["tags"], "2")
        self.assertEqual(json.loads(server.posted["custom_fields"])["11"], "EUR1234.50")
        new_tag = server.objects["tags"][-1]
        self.assertEqual(new_tag["matching_algorithm"], pl.MATCH_NONE)
        path = server.objects["storage_paths"][-1]["path"]
        self.assertEqual(path, "Bank/{{ created_year }}/{{ correspondent }}/{{ title }}")

    async def test_missing_permissions_are_reported(self) -> None:
        server = FakePaperless()
        server.permissions = [p for p in server.permissions if p != "view_paperlesstask"]
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            client = pl.PaperlessClient("http://paperless.local", "secret")
            missing = await client.missing_permissions()
            ok, message = await client.test()
        self.assertEqual(missing, ["PaperlessTask: View (to check the upload result)"])
        self.assertFalse(ok)
        self.assertIn("PaperlessTask: View", message)

    async def test_create_permissions_only_needed_with_create_missing(self) -> None:
        server = FakePaperless()
        server.permissions = [p for p in server.permissions if not p.startswith("add_") or p == "add_document"]
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            without = await pl.PaperlessClient("http://paperless.local", "secret").missing_permissions()
            with_create = await pl.PaperlessClient(
                "http://paperless.local", "secret", create_missing=True
            ).missing_permissions()
        self.assertEqual(without, [])
        self.assertIn("Tag: Add", with_create)

    async def test_403_names_the_step_and_permission(self) -> None:
        server = FakePaperless()
        server.forbidden = {"/api/tasks/"}
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            client = pl.PaperlessClient("http://paperless.local", "secret")
            with self.assertRaises(pl.PaperlessError) as caught:
                await client.poll_task("0f3c-task-uuid", timeout=5)
        self.assertIn("GET /api/tasks/", str(caught.exception))
        self.assertIn("PaperlessTask: View", str(caught.exception))

    async def test_dry_run_reports_missing_without_creating(self) -> None:
        server = FakePaperless()
        with patch.object(pl.httpx, "AsyncClient", mock_client(server)):
            client = pl.PaperlessClient("http://paperless.local", "secret", create_missing=True)
            resolved = await client.resolve(make_doc(correspondent="Nobody"), create_missing=False)
        self.assertIn("correspondents: Nobody", resolved.missing)
        self.assertFalse(any(r.method == "POST" for r in server.requests))

    def test_task_document_id_v10_and_errors(self) -> None:
        v10 = {"status": "success", "related_document_ids": [55], "result_data": {"document_id": 55}}
        self.assertEqual(pl.PaperlessClient._document_id(v10), "55")
        failed = {"status": "failure", "result_data": {"duplicate_of": 12}}
        self.assertIn("Duplicate", pl.PaperlessClient._error(failed))


class AIProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_openai_drops_unsupported_params(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            payload = json.loads(request.content)
            seen.append(payload)
            assert request.url.path == "/v1/chat/completions"
            assert request.headers["Authorization"] == "Bearer k"
            if "temperature" in payload:
                return httpx.Response(400, json={"error": {"message": "temperature unsupported"}})
            return httpx.Response(200, json={"choices": [{
                "message": {"content": [{"type": "text", "text": '{"documents": []}'}]},
                "finish_reason": "stop"}]})

        cfg = {"provider": "openai_compatible", "base_url": "https://api.example/v1/",
               "model": "m", "api_key": "k", "temperature": 0.1}
        with patch.object(ai.httpx, "AsyncClient", mock_client(handler)):
            text = await ai._call_openai(cfg, [{"role": "user", "content": "JSON please"}])
        self.assertEqual(text, '{"documents": []}')
        self.assertEqual(len(seen), 3)
        self.assertNotIn("response_format", seen[-1])
        self.assertNotIn("temperature", seen[-1])

    async def test_ollama_path_and_context(self) -> None:
        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            return httpx.Response(200, json={"message": {"role": "assistant", "content": "{}"}})

        long_prompt = "x" * 90_000
        cfg = {"provider": "ollama", "base_url": "http://localhost:11434/api", "model": "llama3.1",
               "temperature": 0.1}
        with patch.object(ai.httpx, "AsyncClient", mock_client(handler)):
            await ai._call_ollama(cfg, [{"role": "user", "content": long_prompt}])
        payload = json.loads(seen[0].content)
        self.assertEqual(seen[0].url.path, "/api/chat")
        self.assertGreaterEqual(payload["options"]["num_ctx"], 90_000 // 3 + 8192)
        self.assertEqual(payload["format"], "json")
        self.assertFalse(payload["stream"])

    async def test_connection_checks_model(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"models": [{"name": "llama3.1:latest"}]})

        with patch.object(ai.httpx, "AsyncClient", mock_client(handler)):
            ok, _ = await ai.test_connection(
                {"provider": "ollama", "base_url": "http://h:11434", "model": "llama3.1"})
            missing, message = await ai.test_connection(
                {"provider": "ollama", "base_url": "http://h:11434", "model": "qwen3"})
        self.assertTrue(ok)
        self.assertFalse(missing)
        self.assertIn("llama3.1:latest", message)


if __name__ == "__main__":
    unittest.main()
