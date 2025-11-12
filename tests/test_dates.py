from datetime import datetime, timedelta
from docvault.utils.dates import format_date, time_ago, parse_date_range, date_bucket


def test_format_date():
    dt = datetime(2024, 3, 15, 10, 30)
    assert format_date(dt) == "2024-03-15 10:30"
    assert format_date(dt, "%Y-%m-%d") == "2024-03-15"


def test_format_date_string():
    assert "2024" in format_date("2024-03-15T10:30:00")


def test_time_ago_recent():
    now = datetime.utcnow()
    assert time_ago(now - timedelta(seconds=30)) == "just now"
    assert "m ago" in time_ago(now - timedelta(minutes=15))
    assert "h ago" in time_ago(now - timedelta(hours=3))
    assert "d ago" in time_ago(now - timedelta(days=2))


def test_time_ago_old():
    old = datetime.utcnow() - timedelta(days=60)
    assert "ago" not in time_ago(old)


def test_parse_date_range():
    r = parse_date_range("today")
    assert r is not None
    assert r[0] < r[1]

    r = parse_date_range("week")
    assert r is not None

    assert parse_date_range("invalid") is None


def test_date_bucket():
    now = datetime.utcnow()
    assert date_bucket(now) == "today"
    assert date_bucket(now - timedelta(days=1)) == "yesterday"
    assert date_bucket(now - timedelta(days=3)) == "this week"
    assert date_bucket(now - timedelta(days=15)) == "this month"
