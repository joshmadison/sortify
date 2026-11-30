from __future__ import annotations

import json
import re
from typing import Any

import httpx

from .. import config
from ..prompts import build_system_prompt
from ..settings_service import get_ai_config
from .metadata import guess_metadata
from .pdf_tools import PageData


def _configured(cfg: dict[str, Any]) -> bool:
    if not cfg.get("base_url") or not cfg.get("model"):
        return False
    if cfg.get("provider") == "openai_compatible":
        if "openai.com" in cfg["base_url"] and not cfg.get("api_key"):
            return False
    return True


def _endpoint(base_url: str, suffix: str) -> str:
    return base_url.rstrip("/") + suffix


def _ollama_url(base_url: str, suffix: str) -> str:
    """Ollama's native API lives under /api; accept a base URL with or without it."""
    base = base_url.rstrip("/")
    return base + (suffix if base.endswith("/api") else "/api" + suffix)


def _auth_headers(cfg: dict[str, Any]) -> dict[str, str]:
    # Ollama ignores the header, but a reverse proxy in front of it may need it.
    return {"Authorization": f"Bearer {cfg['api_key']}"} if cfg.get("api_key") else {}


def _http_error(response: httpx.Response) -> RuntimeError:
    return RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}")


def _model_listed(model: str, names: list[str]) -> bool:
    wanted = model.casefold()
    for name in names:
        name = name.casefold()
        # Ollama reports "llama3.1:latest" for a model configured as "llama3.1".
        if name == wanted or name == f"{wanted}:latest" or name.split("/")[-1] == wanted:
            return True
    return False


async def test_connection(cfg: dict[str, Any] | None = None) -> tuple[bool, str]:
    cfg = cfg or get_ai_config()
    if not _configured(cfg):
        return False, "Base URL and model are required."
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            if cfg["provider"] == "ollama":
                response = await client.get(
                    _ollama_url(cfg["base_url"], "/tags"), headers=_auth_headers(cfg)
                )
            else:
                response = await client.get(
                    _endpoint(cfg["base_url"], "/models"), headers=_auth_headers(cfg)
                )
        if not response.is_success:
            return False, f"HTTP {response.status_code}: {response.text[:300]}"
        try:
            data = response.json()
        except ValueError:
            return True, "Connection successful (model list not readable)."
        if cfg["provider"] == "ollama":
            names = [str(m.get("name") or m.get("model") or "") for m in data.get("models", [])]
        else:
            names = [str(m.get("id") or "") for m in data.get("data", []) if isinstance(m, dict)]
        if not names:
            return True, "Connection successful."
        if _model_listed(cfg["model"], names):
            return True, f"Connection successful. Model '{cfg['model']}' is available."
        return False, (
            f"Connected, but model '{cfg['model']}' was not found on the server. "
            f"Available: {', '.join(sorted(names)[:12])}{' …' if len(names) > 12 else ''}"
        )
    except Exception as exc:
        return False, f"Connection failed: {exc}"


def _message_text(message: dict[str, Any]) -> str:
    """Chat message content may be a string, a list of parts, or null."""
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            str(part.get("text", "")) for part in content if isinstance(part, dict)
        )
    if message.get("refusal"):
        raise RuntimeError(f"The model refused: {message['refusal']}")
    return ""


async def _call_openai(cfg: dict[str, Any], messages: list[dict[str, str]]) -> str:
    headers = {"Content-Type": "application/json", **_auth_headers(cfg)}
    payload: dict[str, Any] = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 0.1),
        "response_format": {"type": "json_object"},
    }
    url = _endpoint(cfg["base_url"], "/chat/completions")
    async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
        response = await client.post(url, headers=headers, json=payload)
        # Not every model or OpenAI-compatible server supports JSON mode or a
        # custom temperature (e.g. reasoning models). Drop the optional
        # parameters one by one; the prompt itself still demands JSON.
        for optional in ("response_format", "temperature"):
            if response.status_code not in (400, 422):
                break
            payload.pop(optional, None)
            response = await client.post(url, headers=headers, json=payload)
        if not response.is_success:
            raise _http_error(response)
        data = response.json()
    choice = data["choices"][0]
    text = _message_text(choice.get("message") or {})
    if not text and choice.get("finish_reason") == "length":
        raise RuntimeError("The model hit its output limit before answering.")
    return text


def _ollama_context_size(messages: list[dict[str, str]]) -> int:
    # Ollama's default context window is small and silently truncates long
    # prompts. Size it to the input (~3 characters per token) plus room for
    # the answer, rounded up to a power of two.
    chars = sum(len(message["content"]) for message in messages)
    needed = chars // 3 + 8192
    size = 8192
    while size < needed and size < 131072:
        size *= 2
    return size


async def _call_ollama(cfg: dict[str, Any], messages: list[dict[str, str]]) -> str:
    payload = {
        "model": cfg["model"],
        "messages": messages,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": cfg.get("temperature", 0.1),
            "num_ctx": _ollama_context_size(messages),
        },
    }
    async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
        response = await client.post(
            _ollama_url(cfg["base_url"], "/chat"), headers=_auth_headers(cfg), json=payload
        )
        if not response.is_success:
            raise _http_error(response)
        data = response.json()
    return _message_text(data.get("message") or {})


async def _call_model(cfg: dict[str, Any], messages: list[dict[str, str]]) -> str:
    if cfg["provider"] == "ollama":
        return await _call_ollama(cfg, messages)
    return await _call_openai(cfg, messages)


def _extract_json(content: str) -> dict[str, Any]:
    content = content.strip()
    if content.startswith("```"):
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if not match:
            raise ValueError("The model did not return JSON.") from None
        data = json.loads(match.group(0))
    if isinstance(data, list):
        return {"documents": data}
    if not isinstance(data, dict):
        raise ValueError("Unexpected JSON format.")
    return data


def _safe_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any) -> float:
    try:
        return max(0.0, min(1.0, float(value)))
    except (TypeError, ValueError):
        return 0.0


def _clean_tags(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(tag).strip() for tag in value if str(tag).strip()]


def _fallback_document(page: PageData, note: str = "") -> dict[str, Any]:
    meta = guess_metadata(page.text, page.page)
    return {
        "page_start": page.page,
        "page_end": page.page,
        "title": meta["title"],
        "correspondent": "",
        "document_type": "",
        "document_date": meta["document_date"],
        "amount": meta["amount"],
        "due_date": "",
        "tags": [],
        "summary": " ".join(page.text.split())[:400],
        "notes": note,
        "storage_path": "",
        "reference": "",
        "receipt_number": "",
        "sphere": "",
        "branch": "",
        "payment_status": "",
        "completeness": "",
        "confidence": 0.0,
    }


def _text_for_range(pages: list[PageData], start: int, end: int) -> str:
    return "\n".join(page.text for page in pages if start <= page.page <= end)


def _normalize(
    raw_docs: list[dict[str, Any]],
    pages: list[PageData],
    warning_note: str = "",
) -> list[dict[str, Any]]:
    by_page = {page.page: page for page in pages}
    last_page = max(by_page, default=0)
    cleaned: list[dict[str, Any]] = []

    for item in sorted(raw_docs, key=lambda value: _safe_int(value.get("page_start")) or 0):
        start = _safe_int(item.get("page_start"))
        end = _safe_int(item.get("page_end"))
        if start is None or end is None:
            continue
        start = max(1, min(start, last_page))
        end = max(start, min(end, last_page))
        if cleaned and start <= cleaned[-1]["page_end"]:
            start = cleaned[-1]["page_end"] + 1
        if start > end:
            continue

        text = _text_for_range(pages, start, end)
        guessed = guess_metadata(text, start)
        cleaned.append(
            {
                "page_start": start,
                "page_end": end,
                "title": str(item.get("title") or guessed["title"]).strip()[:200],
                "correspondent": str(item.get("correspondent") or "").strip()[:200],
                "document_type": str(item.get("document_type") or "").strip()[:100],
                # Model output uses "date"; page fallbacks use "document_date".
                "document_date": str(
                    item.get("date") or item.get("document_date") or ""
                ).strip()[:10],
                "amount": str(item.get("amount") or "").strip()[:30],
                "due_date": str(item.get("due_date") or "").strip()[:10],
                "tags": _clean_tags(item.get("tags")),
                "summary": str(item.get("summary") or text[:400]).strip()[:2000],
                "notes": " ".join(
                    value
                    for value in (item.get("notes"), warning_note)
                    if value
                ).strip()[:2000],
                "storage_path": str(item.get("storage_path") or "").strip()[:100],
                "reference": str(item.get("reference") or "").strip()[:100],
                "receipt_number": str(item.get("receipt_number") or "").strip()[:100],
                "sphere": str(item.get("sphere") or "").strip()[:50],
                "branch": str(item.get("branch") or "").strip()[:50],
                "payment_status": str(item.get("payment_status") or "").strip()[:50],
                "completeness": str(item.get("completeness") or "").strip()[:50],
                "confidence": _safe_float(item.get("confidence")),
            }
        )

    if not cleaned:
        return [_fallback_document(page, warning_note) for page in pages]

    # Fill gaps so that every page belongs to exactly one document.
    filled: list[dict[str, Any]] = []
    next_page = 1
    for doc in cleaned:
        if doc["page_start"] > next_page:
            for page_no in range(next_page, doc["page_start"]):
                filled.append(_fallback_document(by_page[page_no], warning_note))
        filled.append(doc)
        next_page = doc["page_end"] + 1
    for page_no in range(next_page, last_page + 1):
        filled.append(_fallback_document(by_page[page_no], warning_note))

    return filled


async def propose_documents(pages: list[PageData]) -> tuple[list[dict[str, Any]], str]:
    cfg = get_ai_config()
    if not _configured(cfg):
        return (
            [_fallback_document(page, "No AI configured; page kept as its own document.") for page in pages],
            "No AI configured. Every page was kept as its own document.",
        )

    all_docs: list[dict[str, Any]] = []
    warnings: list[str] = []
    chunk_size = max(1, config.AI_MAX_PAGES_PER_REQUEST)
    system_prompt = build_system_prompt(cfg.get("system_prompt"))

    for offset in range(0, len(pages), chunk_size):
        chunk = pages[offset : offset + chunk_size]
        page_payload = [
            {"page": page.page, "text": " ".join(page.text.split())[:1200]}
            for page in chunk
        ]
        user_prompt = (
            "Analyse the following pages of a scanned binder. "
            "Return the documents as JSON.\n\n"
            + json.dumps(page_payload, ensure_ascii=False)
        )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        try:
            content = await _call_model(cfg, messages)
            data = _extract_json(content)
            raw_docs = data.get("documents", [])
            if not isinstance(raw_docs, list):
                raise ValueError("Field 'documents' is not a list.")
            all_docs.extend(doc for doc in raw_docs if isinstance(doc, dict))
        except Exception as exc:
            warnings.append(f"AI processing failed: {exc}")
            all_docs.extend(_fallback_document(page) for page in chunk)

    note = "AI suggestion; please review." if not warnings else " ".join(warnings)
    normalized = _normalize(all_docs, pages, note)
    if warnings:
        return normalized, " ".join(warnings)
    return normalized, ""
