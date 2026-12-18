"""Data contracts shared by all agents. Agents talk to each other only through these models."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedField(BaseModel):
    value: str  # as printed on the evidence, e.g. "₹12,500"; the Checker compares text
    confidence: float = Field(ge=0, le=1)
    source: Literal["screenshot", "sms"]


class ExtractedRecord(BaseModel):
    utr: ExtractedField | None = None
    amount_inr: ExtractedField | None = None
    txn_datetime: ExtractedField | None = None
    bank: ExtractedField | None = None
    payee_handle: ExtractedField | None = None
    missing_fields: list[str] = []


class TriageResult(BaseModel):
    scam_type: str
    coerced: bool
    hours_since_loss: float = Field(ge=0)
    urgency: Literal["low", "medium", "high"]
    regime: Literal["pre_2027", "from_2027"]  # loss before / from 1 Jan 2027 (RBI directions)


class DraftPack(BaseModel):
    call_script: str
    ncrp_fields: dict[str, str]
    bank_letter: str


class CheckResult(BaseModel):
    passed: bool
    problems: list[str] = []


class CaseFile(BaseModel):
    case_id: str
    record: ExtractedRecord
    triage: TriageResult
    drafts: DraftPack
    ack_number: str | None = None
    reported_at: datetime | None = None
    deadlines: dict[str, date] = {}
    status: Literal["draft", "reported", "bank_reported", "escalation", "closed"] = "draft"
    history: list[str] = []
    # Added for the case screen (step 7). Name/phone are optional and only used in the drafts.
    bank_reported_on: date | None = None
    bank_reference: str | None = None
    victim: dict[str, str] = {}
