from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .config import SETTINGS_PATH
from .prompts import DEFAULT_INSTRUCTIONS, OUTPUT_FORMAT
from .schemas import (
    AISettingsOut,
    AIUpdate,
    PaperlessSettingsOut,
    PaperlessUpdate,
    SettingsOut,
)
from .secrets import decrypt, encrypt
from .services.paperless import CUSTOM_FIELDS

DEFAULT_SETTINGS: dict[str, Any] = {
    "ai": {
        "provider": "openai_compatible",
        "base_url": "https://api.openai.com/v1",
        "model": "",
        "temperature": 0.1,
        "api_key_enc": "",
        "system_prompt": "",
    },
    "paperless": {
        "url": "",
        "token_enc": "",
        "create_missing": False,
        "default_tags": [],
    },
}


def _merge_defaults(raw: dict[str, Any]) -> dict[str, Any]:
    result = json.loads(json.dumps(DEFAULT_SETTINGS))
    for section in ("ai", "paperless"):
        if isinstance(raw.get(section), dict):
            result[section].update(raw[section])
    return result


def load_raw() -> dict[str, Any]:
    if not SETTINGS_PATH.exists():
        return _merge_defaults({})
    try:
        data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return _merge_defaults({})
    return _merge_defaults(data)


def save_raw(data: dict[str, Any]) -> None:
    SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp: Path = SETTINGS_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(SETTINGS_PATH)


def public_settings() -> SettingsOut:
    raw = load_raw()
    ai = raw["ai"]
    paperless = raw["paperless"]
    custom_prompt = str(ai.get("system_prompt") or "").strip()
    return SettingsOut(
        ai=AISettingsOut(
            provider=ai.get("provider", "openai_compatible"),
            base_url=ai.get("base_url", ""),
            model=ai.get("model", ""),
            temperature=float(ai.get("temperature", 0.1)),
            api_key_set=bool(ai.get("api_key_enc")),
            system_prompt=custom_prompt or DEFAULT_INSTRUCTIONS.strip(),
            system_prompt_is_default=not custom_prompt,
            default_system_prompt=DEFAULT_INSTRUCTIONS.strip(),
            output_format=OUTPUT_FORMAT.strip(),
        ),
        paperless=PaperlessSettingsOut(
            url=paperless.get("url", ""),
            create_missing=bool(paperless.get("create_missing", False)),
            default_tags=list(paperless.get("default_tags") or []),
            token_set=bool(paperless.get("token_enc")),
            custom_field_names=list(CUSTOM_FIELDS.values()),
        ),
    )


def get_ai_config() -> dict[str, Any]:
    raw = load_raw()["ai"]
    return {
        "provider": raw.get("provider", "openai_compatible"),
        "base_url": raw.get("base_url", ""),
        "model": raw.get("model", ""),
        "temperature": float(raw.get("temperature", 0.1)),
        "api_key": decrypt(raw.get("api_key_enc", "")),
        "system_prompt": str(raw.get("system_prompt") or ""),
    }


def get_paperless_config() -> dict[str, Any]:
    raw = load_raw()["paperless"]
    return {
        "url": raw.get("url", "").rstrip("/"),
        "token": decrypt(raw.get("token_enc", "")),
        "create_missing": bool(raw.get("create_missing", False)),
        "default_tags": list(raw.get("default_tags") or []),
    }


def _origin(url: str) -> tuple[str, str]:
    parts = urlsplit((url or "").strip())
    return parts.scheme.lower(), parts.netloc.lower()


def update_ai(payload: AIUpdate) -> SettingsOut:
    raw = load_raw()
    ai = raw["ai"]
    # A stored key must never follow the URL to a different server: if the
    # host changes and no new key is given, forget the old one.
    if _origin(payload.base_url) != _origin(ai.get("base_url", "")) and not payload.api_key:
        ai["api_key_enc"] = ""
    ai["provider"] = payload.provider
    ai["base_url"] = payload.base_url.strip()
    ai["model"] = payload.model.strip()
    ai["temperature"] = payload.temperature
    if payload.api_key:
        ai["api_key_enc"] = encrypt(payload.api_key.strip())
    if payload.system_prompt is not None:
        prompt = payload.system_prompt.strip()
        # Store only real customisations; the default stays implicit so
        # future improvements to it reach existing installations.
        ai["system_prompt"] = "" if prompt == DEFAULT_INSTRUCTIONS.strip() else prompt
    save_raw(raw)
    return public_settings()


def update_paperless(payload: PaperlessUpdate) -> SettingsOut:
    raw = load_raw()
    paperless = raw["paperless"]
    # Same rule as for the AI key: a new host needs the token entered again.
    if _origin(payload.url) != _origin(paperless.get("url", "")) and not payload.token:
        paperless["token_enc"] = ""
    paperless["url"] = payload.url.strip().rstrip("/")
    paperless["create_missing"] = payload.create_missing
    paperless["default_tags"] = [
        tag.strip() for tag in payload.default_tags if tag.strip()
    ]
    if payload.token:
        paperless["token_enc"] = encrypt(payload.token.strip())
    save_raw(raw)
    return public_settings()
