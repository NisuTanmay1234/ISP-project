from datetime import datetime, timedelta, timezone

def calculate_deadlines(reported_at: datetime) -> dict[str, datetime]:
    """Demo tracker offsets from report time; not a statement of legal deadlines."""
    if reported_at.tzinfo is None:
        reported_at = reported_at.replace(tzinfo=timezone.utc)
    return {"follow_up_5_day": reported_at + timedelta(days=5), "follow_up_45_day": reported_at + timedelta(days=45)}

def status_summary(status: str, ack_number: str | None) -> str:
    return f"Status: {status}. Acknowledgement: {ack_number or 'Not entered'}."
