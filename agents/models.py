from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field

class ExtractedField(BaseModel):
    value: Optional[str | float] = None
    confidence: float = Field(default=0.0, ge=0, le=1)
    source: Literal["screenshot", "sms", "manual", "unknown"] = "unknown"

class ExtractedRecord(BaseModel):
    utr: ExtractedField = Field(default_factory=ExtractedField)
    amount_inr: ExtractedField = Field(default_factory=ExtractedField)
    txn_datetime: ExtractedField = Field(default_factory=ExtractedField)
    bank: ExtractedField = Field(default_factory=ExtractedField)
    payee_handle: ExtractedField = Field(default_factory=ExtractedField)
    missing_fields: list[str] = Field(default_factory=list)

class TriageResult(BaseModel):
    scam_type: str = "Unclassified"
    coerced: bool = False
    hours_since_loss: Optional[float] = None
    urgency: Literal["urgent", "high", "standard", "unknown"] = "unknown"
    regime: str = "Needs human verification"
    rationale: str = ""

class DraftPack(BaseModel):
    call_script: str
    ncrp_fields: dict[str, str]
    bank_letter: str

class CheckResult(BaseModel):
    passed: bool
    problems: list[str] = Field(default_factory=list)
    checked_at: datetime = Field(default_factory=datetime.utcnow)

class CaseFile(BaseModel):
    case_id: str
    record: ExtractedRecord
    triage: TriageResult
    drafts: Optional[DraftPack] = None
    ack_number: Optional[str] = None
    reported_at: Optional[datetime] = None
    deadlines: dict[str, Optional[datetime]] = Field(default_factory=dict)
    status: str = "Draft"
    history: list[str] = Field(default_factory=list)
