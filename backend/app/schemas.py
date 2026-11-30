from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ReviewStatus = Literal["proposed", "approved", "rejected"]
PushStatus = Literal["not_pushed", "pushing", "pushed", "failed"]


class DocumentOut(BaseModel):
    id: str
    job_id: str
    page_start: int
    page_end: int
    title: str
    correspondent: str
    document_type: str
    document_date: str
    amount: str
    due_date: str
    tags: list[str]
    summary: str
    notes: str
    storage_path: str
    reference: str
    receipt_number: str
    sphere: str
    branch: str
    payment_status: str
    completeness: str
    confidence: float
    review_status: ReviewStatus
    push_status: PushStatus
    paperless_task_id: str
    paperless_document_id: str
    error: str
    created_at: str
    updated_at: str


class JobSummary(BaseModel):
    id: str
    filename: str
    status: str
    stage: str
    progress: int
    page_count: int
    warning: str
    error: str
    created_at: str
    updated_at: str


class JobOut(JobSummary):
    documents: list[DocumentOut] = Field(default_factory=list)


class DocumentUpdate(BaseModel):
    page_start: int | None = None
    page_end: int | None = None
    title: str | None = None
    correspondent: str | None = None
    document_type: str | None = None
    document_date: str | None = None
    amount: str | None = None
    due_date: str | None = None
    tags: list[str] | None = None
    summary: str | None = None
    notes: str | None = None
    storage_path: str | None = None
    reference: str | None = None
    receipt_number: str | None = None
    sphere: str | None = None
    branch: str | None = None
    payment_status: str | None = None
    completeness: str | None = None
    review_status: ReviewStatus | None = None


class AIUpdate(BaseModel):
    provider: Literal["openai_compatible", "ollama"] = "openai_compatible"
    base_url: str = ""
    model: str = ""
    api_key: str | None = None
    temperature: float = 0.1
    # None keeps the stored prompt; "" resets it to the built-in default.
    system_prompt: str | None = Field(default=None, max_length=20000)


class PaperlessUpdate(BaseModel):
    url: str = ""
    token: str | None = None
    create_missing: bool = False
    default_tags: list[str] = Field(default_factory=list)


class AISettingsOut(BaseModel):
    provider: str
    base_url: str
    model: str
    temperature: float
    api_key_set: bool
    system_prompt: str
    system_prompt_is_default: bool
    default_system_prompt: str
    output_format: str


class PaperlessSettingsOut(BaseModel):
    url: str
    create_missing: bool
    default_tags: list[str]
    token_set: bool
    custom_field_names: list[str]


class SettingsOut(BaseModel):
    ai: AISettingsOut
    paperless: PaperlessSettingsOut


class TestResult(BaseModel):
    ok: bool
    message: str


class PushRequest(BaseModel):
    dry_run: bool = False


class PushDocumentResult(BaseModel):
    document_id: str
    filename: str
    ok: bool
    message: str
    task_id: str = ""
    paperless_document_id: str = ""


class PushReport(BaseModel):
    ok: bool
    dry_run: bool
    documents: list[PushDocumentResult]
