from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ContactOut(ORMModel):
    id: int
    vacancy_id: int
    name: str
    role: str
    email: str | None = None
    telegram: str | None = None
    linkedin_url: str | None = None
    source: str
    confidence: float
    verified: bool


class ArtifactOut(ORMModel):
    id: int
    vacancy_id: int
    contact_id: int | None = None
    type: str
    content: str
    version: int
    created_at: datetime


class EventOut(ORMModel):
    id: int
    vacancy_id: int | None = None
    type: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class VacancySummary(ORMModel):
    id: int
    title: str
    company: str
    source: str
    url: str
    score: int
    status: str
    salary: str | None = None
    location: str | None = None
    channel: str | None = None
    created_at: datetime
    updated_at: datetime


class ApprovalSummary(BaseModel):
    id: int
    vacancy_id: int
    vacancy_title: str
    company: str
    channel: str
    status: str
    artifact_version: int
    risk_flags: list[str] = Field(default_factory=list)
    created_at: datetime
    decided_at: datetime | None = None
    score: int = 0


class VacancyDetail(VacancySummary):
    description: str
    contacts: list[ContactOut] = Field(default_factory=list)
    artifacts: list[ArtifactOut] = Field(default_factory=list)
    approval: ApprovalSummary | None = None
    events: list[EventOut] = Field(default_factory=list)


class ApprovalDetail(ApprovalSummary):
    contact: ContactOut | None = None
    artifacts: list[ArtifactOut] = Field(default_factory=list)
    vacancy: VacancySummary
    comment: str | None = None


class DecisionRequest(BaseModel):
    decision: Literal["approve", "skip", "regenerate", "edit"]
    artifact_version: int = Field(ge=1)
    comment: str = ""
    idempotency_key: str = Field(min_length=1, max_length=160)
    artifact_id: int | None = None
    content: str | None = None


class DecisionResponse(BaseModel):
    id: int
    status: str
    action_id: int | None = None
    channel: str
    artifact_version: int
    message: str | None = None


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
class ResetResponse(BaseModel):
    status: Literal["reset"]


class ArtifactEditRequest(BaseModel):
    content: str = Field(min_length=1)
    artifact_version: int | None = Field(default=None, ge=1)


class RunOut(ORMModel):
    id: int
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    summary: str


class SourceOut(ORMModel):
    id: int
    name: str
    status: str
    last_sync_at: datetime | None = None
    detail: str


class ChannelOut(ORMModel):
    id: int
    name: str
    status: str
    daily_limit: int
    used_today: int


# ADR: docs/adr/0005-002-core-summary-alert-merge.md
class AlertOut(BaseModel):
    type: str
    channel: str | None = None
    message: str


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
class AlertRecordOut(ORMModel):
    id: int
    type: str
    severity: str
    dedupe_key: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    delivered_at: datetime | None = None
    ack_at: datetime | None = None


class LastRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    started_at: datetime
    finished_at: datetime | None = None
    summary: str


class SummaryOut(BaseModel):
    counts: dict[str, int]
    approvals_pending: int
    last_run: LastRunOut | None = None
    alerts: list[AlertOut] = Field(default_factory=list)


class SettingsOut(BaseModel):
    profile_name: str
    email_daily_limit: int
    form_daily_limit: int
    telegram_daily_limit: int
    linkedin_daily_limit: int
    suppressions: list[str] = Field(default_factory=list)


class SettingsUpdate(BaseModel):
    profile_name: str | None = Field(default=None, min_length=1, max_length=120)
    email_daily_limit: int | None = Field(default=None, ge=0, le=100)
    form_daily_limit: int | None = Field(default=None, ge=0, le=100)
    telegram_daily_limit: int | None = Field(default=None, ge=0, le=100)
    linkedin_daily_limit: int | None = Field(default=None, ge=0, le=100)
    suppressions: list[str] | None = Field(default=None, max_length=500)


class ItemsResponse(BaseModel):
    items: list[Any]


class VacanciesResponse(BaseModel):
    items: list[VacancySummary]
    total: int
    limit: int
    offset: int
