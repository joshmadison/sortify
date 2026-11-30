from __future__ import annotations

from fastapi import APIRouter

from ..schemas import (
    AIUpdate,
    PaperlessUpdate,
    SettingsOut,
    TestResult,
)
from ..services.ai import test_connection as test_ai_connection
from ..services.paperless import PaperlessClient
from ..settings_service import (
    get_ai_config,
    get_paperless_config,
    public_settings,
    update_ai,
    update_paperless,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsOut)
def get_settings() -> SettingsOut:
    return public_settings()


@router.put("/ai", response_model=SettingsOut)
def save_ai(payload: AIUpdate) -> SettingsOut:
    return update_ai(payload)


@router.put("/paperless", response_model=SettingsOut)
def save_paperless(payload: PaperlessUpdate) -> SettingsOut:
    return update_paperless(payload)


@router.post("/test/ai", response_model=TestResult)
async def test_ai() -> TestResult:
    ok, message = await test_ai_connection(get_ai_config())
    return TestResult(ok=ok, message=message)


@router.post("/test/paperless", response_model=TestResult)
async def test_paperless() -> TestResult:
    cfg = get_paperless_config()
    client = PaperlessClient(cfg["url"], cfg["token"])
    ok, message = await client.test()
    return TestResult(ok=ok, message=message)
