"""Paperless-ngx REST client.

Verified against the Paperless-ngx source (API versions 9 and 10, release
line 3.x) and the API documentation:

* Auth: ``Authorization: Token <token>``.
* Versioning: ``Accept: application/json; version=N``. Current servers accept
  9 and 10; an unsupported version answers ``406``. We try 10, then 9, then
  fall back to no version header for old servers.
* ``POST /api/documents/post_document/`` takes multipart fields ``document``,
  ``title``, ``created`` (date or datetime), ``correspondent``,
  ``document_type``, ``storage_path``, repeated ``tags`` and ``custom_fields``
  (JSON: list of ids or an object ``{id: value}``). It returns the consume
  task UUID as a plain JSON string.
* ``GET /api/tasks/?task_id=<uuid>``: v10 is paginated, has lowercase
  ``status`` and ``related_document_ids``; v9 is a plain list with uppercase
  ``status``, ``result`` and ``related_document``. Both are handled.
* Custom field values are validated per data type: monetary needs two
  decimals with an optional ISO currency prefix (``EUR123.45``), strings are
  limited to 128 characters, select values must be the option *id* (API v7+;
  earlier versions used the option index).
"""
from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from .. import config
from ..schemas import DocumentOut

API_VERSIONS = ("10", "9")
MAX_TITLE = 128
MAX_STRING_FIELD = 128
MATCH_NONE = 0

# Paperless custom field name for each document attribute. Create fields with
# these names in Paperless (any data type that fits) to have them filled.
CUSTOM_FIELDS: dict[str, str] = {
    "reference": "File reference",
    "receipt_number": "Receipt number",
    "amount": "Amount",
    "due_date": "Due date",
    "payment_status": "Payment status",
    "sphere": "Sphere",
    "branch": "Business branch",
    "completeness": "Completeness",
    "document_id": "Document ID",
    "review_status": "Review status",
}

# Storage paths created by this app file documents by year and correspondent.
STORAGE_PATH_TEMPLATE = "{name}/{{{{ created_year }}}}/{{{{ correspondent }}}}/{{{{ title }}}}"

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_NEW_DOC_ID = re.compile(r"(?:document id|document_id)\D{0,5}(\d+)", re.IGNORECASE)


# Paperless permission codenames Sortify needs, with the name of the row and
# column in Paperless' user/group permission dialog.
REQUIRED_PERMISSIONS: dict[str, str] = {
    "add_document": "Document: Add",
    "view_paperlesstask": "PaperlessTask: View (to check the upload result)",
    "view_correspondent": "Correspondent: View",
    "view_documenttype": "DocumentType: View",
    "view_tag": "Tag: View",
    "view_storagepath": "StoragePath: View",
    "view_customfield": "CustomField: View",
}
CREATE_PERMISSIONS: dict[str, str] = {
    "add_correspondent": "Correspondent: Add",
    "add_documenttype": "DocumentType: Add",
    "add_tag": "Tag: Add",
    "add_storagepath": "StoragePath: Add",
}
# Which permission a 403 on an endpoint most likely points to.
_ENDPOINT_PERMISSION = {
    "/api/tasks/": "PaperlessTask: View",
    "/api/documents/post_document/": "Document: Add",
    "/api/correspondents/": "Correspondent",
    "/api/document_types/": "DocumentType",
    "/api/tags/": "Tag",
    "/api/storage_paths/": "StoragePath",
    "/api/custom_fields/": "CustomField",
}


class PaperlessError(Exception):
    pass


@dataclass
class ResolvedMetadata:
    title: str
    created: str
    correspondent_id: int | None = None
    document_type_id: int | None = None
    tag_ids: list[int] = field(default_factory=list)
    storage_path_id: int | None = None
    custom_fields: dict[str, Any] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _items(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if isinstance(data, dict) and isinstance(data.get("results"), list):
        return [item for item in data["results"] if isinstance(item, dict)]
    return []


def _valid_date(value: str) -> bool:
    if not _ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def convert_custom_field_value(
    field_def: dict[str, Any], raw: str
) -> tuple[Any, str | None]:
    """Convert a text value to what Paperless expects for the field's type.

    Returns ``(value, None)`` on success or ``(None, reason)`` if the value
    cannot be stored in this field.
    """
    data_type = str(field_def.get("data_type") or "string")
    value = raw.strip()

    if data_type in ("string", "longtext"):
        if data_type == "string" and len(value) > MAX_STRING_FIELD:
            return value[:MAX_STRING_FIELD], None
        return value, None

    if data_type == "monetary":
        match = re.fullmatch(r"([A-Za-z]{3})?\s*(-?[\d.,]+)", value)
        if not match:
            return None, f"'{value}' is not an amount"
        currency = (match.group(1) or "EUR").upper()
        number = match.group(2)
        if "," in number and "." in number:
            number = number.replace(".", "").replace(",", ".")
        else:
            number = number.replace(",", ".")
        try:
            amount = Decimal(number).quantize(Decimal("0.01"))
        except InvalidOperation:
            return None, f"'{value}' is not an amount"
        return f"{currency}{amount}", None

    if data_type == "date":
        return (value, None) if _valid_date(value) else (None, f"'{value}' is not a date")

    if data_type == "integer":
        try:
            return int(Decimal(value.replace(",", "."))), None
        except (InvalidOperation, ValueError):
            return None, f"'{value}' is not a whole number"

    if data_type == "float":
        try:
            return float(value.replace(",", ".")), None
        except ValueError:
            return None, f"'{value}' is not a number"

    if data_type == "boolean":
        lowered = value.casefold()
        if lowered in ("true", "yes", "1", "y"):
            return True, None
        if lowered in ("false", "no", "0", "n"):
            return False, None
        return None, f"'{value}' is not yes/no"

    if data_type == "url":
        return (value, None) if re.match(r"https?://", value) else (None, f"'{value}' is not a URL")

    if data_type == "select":
        options = (field_def.get("extra_data") or {}).get("select_options") or []
        for index, option in enumerate(options):
            if isinstance(option, dict):  # API v7+: {"id": ..., "label": ...}
                if str(option.get("label", "")).casefold() == value.casefold():
                    return option.get("id"), None
            elif str(option).casefold() == value.casefold():  # legacy: index
                return index, None
        labels = [o.get("label") if isinstance(o, dict) else o for o in options]
        return None, f"'{value}' is not one of the options {labels}"

    return None, f"field type '{data_type}' is not supported"


class PaperlessClient:
    def __init__(self, url: str, token: str, create_missing: bool = False):
        self.url = (url or "").rstrip("/")
        self.token = token or ""
        self.create_missing = create_missing
        self._cache: dict[tuple[str, str], int] = {}
        self._custom_fields: dict[str, dict[str, Any]] | None = None
        # Candidate API versions; "" means "send no version header".
        self._versions: list[str] = [*API_VERSIONS, ""]
        self.server_version = ""

    @property
    def api_version(self) -> str:
        return self._versions[0]

    def _headers(self) -> dict[str, str]:
        headers = {"Authorization": f"Token {self.token}"}
        if self.api_version:
            headers["Accept"] = f"application/json; version={self.api_version}"
        return headers

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        if not self.url or not self.token:
            raise PaperlessError("Paperless URL or token missing.")
        url = path if path.startswith("http") else self.url + path
        async with httpx.AsyncClient(timeout=config.PAPERLESS_TIMEOUT_SECONDS) as client:
            while True:
                response = await client.request(method, url, headers=self._headers(), **kwargs)
                # 406 = API version not supported by this server: step down.
                if response.status_code == 406 and len(self._versions) > 1:
                    self._versions.pop(0)
                    continue
                break
        self.server_version = response.headers.get("X-Version", self.server_version)
        if response.status_code == 403:
            endpoint = path.split("?")[0]
            needed = _ENDPOINT_PERMISSION.get(endpoint, "")
            if needed and method != "GET" and ":" not in needed:
                needed += ": Add"
            elif needed and ":" not in needed:
                needed += ": View"
            hint = f" It probably needs the permission \"{needed}\"." if needed else ""
            raise PaperlessError(
                f"Paperless refused {method} {endpoint} (HTTP 403): the Paperless user "
                f"of this API token lacks a permission.{hint} Grant it in Paperless under "
                "Settings → Users & Groups, or use a token of a user who has it."
            )
        if not response.is_success:
            raise PaperlessError(
                f"Paperless HTTP {response.status_code}: {response.text[:500]}"
            )
        if response.status_code == 204 or not response.content:
            return {}
        return response.json()

    async def _list_all(self, kind: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Fetch every page of a list endpoint."""
        results: list[dict[str, Any]] = []
        page = 1
        while True:
            data = await self._request(
                "GET", f"/api/{kind}/", params={**(params or {}), "page_size": 100, "page": page}
            )
            results.extend(_items(data))
            if not (isinstance(data, dict) and data.get("next")):
                return results
            page += 1

    async def missing_permissions(self, create_missing: bool | None = None) -> list[str] | None:
        """Permissions the token's user lacks, or None if Paperless won't say.

        Reads /api/ui_settings/, which lists the user's permission codenames.
        """
        if create_missing is None:
            create_missing = self.create_missing
        try:
            data = await self._request("GET", "/api/ui_settings/")
        except PaperlessError:
            return None
        if not isinstance(data, dict) or not isinstance(data.get("permissions"), list):
            return None
        if isinstance(data.get("user"), dict) and data["user"].get("is_superuser"):
            return []
        granted = {str(perm).split(".")[-1] for perm in data["permissions"]}
        needed = {**REQUIRED_PERMISSIONS, **(CREATE_PERMISSIONS if create_missing else {})}
        return [label for codename, label in needed.items() if codename not in granted]

    async def test(self) -> tuple[bool, str]:
        try:
            data = await self._request("GET", "/api/documents/", params={"page_size": 1})
            count = data.get("count", "?") if isinstance(data, dict) else "?"
            fields = await self._custom_field_defs()
            present = [name for name in CUSTOM_FIELDS.values() if name.casefold() in fields]
            details = [f"{count} documents"]
            if self.server_version:
                details.append(f"Paperless {self.server_version}")
            details.append(f"API v{self.api_version}" if self.api_version else "default API version")
            details.append(f"{len(present)}/{len(CUSTOM_FIELDS)} custom fields found")
            missing = await self.missing_permissions()
            if missing:
                return False, (
                    "Connected, but the Paperless user of this token is missing permissions "
                    "needed for sending: " + "; ".join(missing) + ". Grant them in Paperless "
                    "under Settings → Users & Groups."
                )
            if missing is None:
                details.append("permissions could not be checked")
            return True, "Connection successful (" + ", ".join(details) + ")."
        except Exception as exc:
            return False, f"Connection failed: {exc}"

    async def _find(self, kind: str, name: str) -> int | None:
        key = (kind, name.casefold())
        if key in self._cache:
            return self._cache[key]
        try:
            candidates = _items(
                await self._request(
                    "GET", f"/api/{kind}/", params={"name__iexact": name, "page_size": 100}
                )
            )
        except PaperlessError:
            # Fall back to scanning all objects if the filter is rejected.
            candidates = await self._list_all(kind)
        for item in candidates:
            if str(item.get("name", "")).casefold() == name.casefold():
                object_id = int(item["id"])
                self._cache[key] = object_id
                return object_id
        return None

    async def _create(self, kind: str, name: str) -> int:
        # MATCH_NONE: objects created by this app never auto-assign themselves
        # to other documents through Paperless' matching.
        payload: dict[str, Any] = {"name": name, "matching_algorithm": MATCH_NONE}
        if kind == "storage_paths":
            # The name ends up inside a Paperless template: strip template
            # syntax so an AI suggestion cannot inject template code.
            folder = re.sub(r"[{}%/\\]", "-", name).replace("..", "-").strip(" .-") or "Sortify"
            payload["path"] = STORAGE_PATH_TEMPLATE.format(name=folder)
        data = await self._request("POST", f"/api/{kind}/", json=payload)
        object_id = int(data["id"])
        self._cache[(kind, name.casefold())] = object_id
        return object_id

    async def _ensure(
        self,
        kind: str,
        name: str,
        missing: list[str],
        create_missing: bool,
    ) -> int | None:
        if not name:
            return None
        found = await self._find(kind, name)
        if found:
            return found
        if create_missing:
            return await self._create(kind, name)
        missing.append(f"{kind.replace('_', ' ')}: {name}")
        return None

    async def _custom_field_defs(self) -> dict[str, dict[str, Any]]:
        if self._custom_fields is None:
            try:
                items = await self._list_all("custom_fields")
            except PaperlessError:
                items = []
            self._custom_fields = {
                str(item.get("name", "")).casefold(): item
                for item in items
                if item.get("id") is not None
            }
        return self._custom_fields

    async def resolve(
        self,
        doc: DocumentOut,
        create_missing: bool | None = None,
    ) -> ResolvedMetadata:
        create = self.create_missing if create_missing is None else create_missing
        title = (doc.title or f"Document {doc.id}").strip()
        resolved = ResolvedMetadata(title=title[:MAX_TITLE], created="")
        if len(title) > MAX_TITLE:
            resolved.warnings.append(f"Title shortened to {MAX_TITLE} characters.")
        if doc.document_date:
            if _valid_date(doc.document_date):
                resolved.created = doc.document_date
            else:
                resolved.warnings.append(f"Date '{doc.document_date}' ignored (not YYYY-MM-DD).")

        if doc.correspondent:
            resolved.correspondent_id = await self._ensure(
                "correspondents", doc.correspondent, resolved.missing, create
            )
        if doc.document_type:
            resolved.document_type_id = await self._ensure(
                "document_types", doc.document_type, resolved.missing, create
            )
        if doc.storage_path:
            resolved.storage_path_id = await self._ensure(
                "storage_paths", doc.storage_path, resolved.missing, create
            )

        for tag in dict.fromkeys(doc.tags):
            tag_id = await self._ensure("tags", tag, resolved.missing, create)
            if tag_id:
                resolved.tag_ids.append(tag_id)

        defs = await self._custom_field_defs()
        values = {
            "reference": doc.reference,
            "receipt_number": doc.receipt_number,
            "amount": doc.amount,
            "due_date": doc.due_date,
            "payment_status": doc.payment_status,
            "sphere": doc.sphere,
            "branch": doc.branch,
            "completeness": doc.completeness,
            "document_id": doc.id,
            "review_status": doc.review_status,
        }
        for attr, raw in values.items():
            if not raw:
                continue
            name = CUSTOM_FIELDS[attr]
            field_def = defs.get(name.casefold())
            if field_def is None:
                resolved.warnings.append(f"Custom field '{name}' does not exist in Paperless.")
                continue
            value, problem = convert_custom_field_value(field_def, str(raw))
            if problem:
                resolved.warnings.append(f"Custom field '{name}' skipped: {problem}.")
                continue
            resolved.custom_fields[str(field_def["id"])] = value
        return resolved

    async def post_document(
        self,
        pdf_bytes: bytes,
        filename: str,
        resolved: ResolvedMetadata,
    ) -> str:
        # Every form field goes in as its own multipart part, which also keeps
        # repeated "tags" fields intact.
        parts: list[tuple[str, tuple[None, str] | tuple[str, bytes, str]]] = [
            ("title", (None, resolved.title)),
        ]
        if resolved.created:
            parts.append(("created", (None, resolved.created)))
        if resolved.correspondent_id:
            parts.append(("correspondent", (None, str(resolved.correspondent_id))))
        if resolved.document_type_id:
            parts.append(("document_type", (None, str(resolved.document_type_id))))
        if resolved.storage_path_id:
            parts.append(("storage_path", (None, str(resolved.storage_path_id))))
        for tag_id in resolved.tag_ids:
            parts.append(("tags", (None, str(tag_id))))
        if resolved.custom_fields:
            parts.append(("custom_fields", (None, json.dumps(resolved.custom_fields))))
        parts.append(("document", (filename, pdf_bytes, "application/pdf")))

        result = await self._request("POST", "/api/documents/post_document/", files=parts)
        if isinstance(result, str) and result:
            return result
        if isinstance(result, dict):
            task_id = result.get("task_id") or result.get("uuid")
            if task_id:
                return str(task_id)
        raise PaperlessError(f"No task ID in response: {result}")

    async def poll_task(self, task_id: str, timeout: int = 120) -> tuple[str, str, str]:
        """Wait for a consume task. Returns (status, document_id, error)."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while loop.time() < deadline:
            data = await self._request("GET", "/api/tasks/", params={"task_id": task_id})
            item = next(
                (entry for entry in _items(data) if str(entry.get("task_id")) == task_id),
                None,
            )
            if item:
                status = str(item.get("status", "")).upper()
                if status == "SUCCESS":
                    return "SUCCESS", self._document_id(item), ""
                if status in ("FAILURE", "REVOKED"):
                    return "FAILURE", "", self._error(item) or "Paperless task failed."
            await asyncio.sleep(2)
        return "TIMEOUT", "", "Paperless task did not finish in time."

    @staticmethod
    def _document_id(item: dict[str, Any]) -> str:
        ids = item.get("related_document_ids")  # API v10
        if isinstance(ids, list) and ids:
            return str(ids[0])
        if item.get("related_document"):  # API v9
            return str(item["related_document"])
        result_data = item.get("result_data")
        if isinstance(result_data, dict) and result_data.get("document_id"):
            return str(result_data["document_id"])
        match = _NEW_DOC_ID.search(str(item.get("result") or ""))
        return match.group(1) if match else ""

    @staticmethod
    def _error(item: dict[str, Any]) -> str:
        result_data = item.get("result_data")
        if isinstance(result_data, dict):
            for key in ("error_message", "reason"):
                if result_data.get(key):
                    return str(result_data[key])
            if result_data.get("duplicate_of"):
                return f"Duplicate of Paperless document {result_data['duplicate_of']}."
        return str(item.get("result") or "")
