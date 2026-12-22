"""Data contracts shared by all agents. Agents talk to each other only through these models."""

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# Where a value came from: read off the evidence, said to the voice intake bot (#35), or typed by the victim.
Source = Literal["screenshot", "sms", "voice", "typed"]


class ExtractedField(BaseModel):
    value: str  # as printed on the evidence, e.g. "₹12,500"; the Checker compares text
    confidence: float = Field(ge=0, le=1)
    source: Source


class IntakeAnswer(BaseModel):
    """One answer to one fixed question from the voice intake bot (#35).

    The bot only proposes a value; it counts once the victim confirms it on step 4 (ADR 014).
    """

    question_id: str  # id of the question in the bot's fixed list, e.g. "amount"
    transcript: str  # what the victim said (speech-to-text) or typed, as received
    value: Optional[str] = None  # parsed value for the form field; None if it could not be parsed
    source: Literal["voice", "typed"]
    confirmed: bool = False


class ExtractedRecord(BaseModel):
    utr: Optional[ExtractedField] = None
    amount_inr: Optional[ExtractedField] = None
    txn_datetime: Optional[ExtractedField] = None
    bank: Optional[ExtractedField] = None
    payee_handle: Optional[ExtractedField] = None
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


class Attachment(BaseModel):
    """A supporting file the person uploaded (Documents agent). Stored, never verified."""
    id: str = Field(pattern=r"^[a-f0-9]{16}$")
    name: str = Field(max_length=120)
    kind: Literal["png", "jpeg", "webp", "pdf"]
    size: int = Field(ge=1)


class CaseFile(BaseModel):
    case_id: str
    record: ExtractedRecord
    triage: TriageResult
    drafts: DraftPack
    ack_number: Optional[str] = None
    attachments: list[Attachment] = []
    reported_at: Optional[datetime] = None
    deadlines: dict[str, date] = {}
    status: Literal["draft", "reported", "bank_reported", "escalation", "closed"] = "draft"
    history: list[str] = []
    # Added for the case screen (step 7). Name/phone are optional and only used in the drafts.
    bank_reported_on: Optional[date] = None
    bank_reference: Optional[str] = None
    victim: dict[str, str] = {}
    # Call companion (step 5): what the 1930 officer told the person to do, masked (demo.mask) before saving.
    officer_notes: Optional[str] = None
    # How the money went, as confirmed (a key of demo.CHANNELS, "" if not known): the letters name only this channel.
    payment_method: str = ""


class Guidance(BaseModel):
    """What the person should do now (Guidance and Safety agent, agents/guidance/guidance.py)."""
    urgent: bool
    headline: str
    steps: list[str]
    note: str


class Source(BaseModel):
    id: str
    document: str
    url: Optional[str] = None


class Answer(BaseModel):
    """A reply of the question assistant (agents/rag/assistant.py, #109). Numbers and dates come from params,
    filled by code; citations are ids of passages the search returned."""
    type: Literal["in_scope", "general", "refuse"]
    answer: str
    citations: list[str] = []
    params: dict[str, str] = {}
    follow_up: str = ""
    confidence: float = Field(ge=0, le=1)
    mode: Literal["ai", "retrieval"]
    label: str = ""  # "General advice, not from the official rules." for type general
    sources: list[Source] = []
    note: str = ""  # why the AI's answer wasn't used, e.g. "ai off", "check: a number not from a cited passage"


class ReviewIssue(BaseModel):
    """A problem with the confirmed summary (Review agent, agents/review/review.py)."""
    field: str
    level: Literal["error", "warning"]
    message: str
