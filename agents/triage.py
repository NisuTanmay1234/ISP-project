from datetime import datetime, timezone
from agents.models import ExtractedRecord, TriageResult

def triage_case(record: ExtractedRecord, loss_datetime: datetime | None, coerced: bool, scam_type: str) -> TriageResult:
    hours = None
    if loss_datetime:
        if loss_datetime.tzinfo is None:
            loss_datetime = loss_datetime.replace(tzinfo=timezone.utc)
        hours = max(0.0, (datetime.now(timezone.utc) - loss_datetime.astimezone(timezone.utc)).total_seconds()/3600)
    urgency = "urgent" if hours is not None and hours <= 24 else ("high" if coerced or record.missing_fields else "standard")
    return TriageResult(scam_type=scam_type or "Unclassified", coerced=coerced, hours_since_loss=hours, urgency=urgency, regime="Verify current RBI/MHA/cybercrime guidance; no rule is asserted by this demo", rationale="Urgency is a prompt to report promptly, not a legal finding.")
