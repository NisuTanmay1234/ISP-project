from datetime import datetime, timezone
from agents.tracker import calculate_deadlines

def test_demo_deadlines_are_calendar_offsets():
    start = datetime(2026, 12, 19, 10, tzinfo=timezone.utc)
    result = calculate_deadlines(start)
    assert (result["follow_up_5_day"] - start).days == 5
    assert (result["follow_up_45_day"] - start).days == 45
