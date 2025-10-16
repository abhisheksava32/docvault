from datetime import datetime, timedelta


def format_date(dt, fmt="%Y-%m-%d %H:%M"):
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    return dt.strftime(fmt)


def time_ago(dt):
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    now = datetime.utcnow()
    delta = now - dt
    seconds = delta.total_seconds()

    if seconds < 60:
        return "just now"
    if seconds < 3600:
        mins = int(seconds / 60)
        return f"{mins}m ago"
    if seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours}h ago"
    if seconds < 604800:
        days = int(seconds / 86400)
        return f"{days}d ago"
    if seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks}w ago"
    return dt.strftime("%Y-%m-%d")


def parse_date_range(range_str):
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    ranges = {
        "today": (today, today + timedelta(days=1)),
        "yesterday": (today - timedelta(days=1), today),
        "week": (today - timedelta(days=7), today + timedelta(days=1)),
        "month": (today - timedelta(days=30), today + timedelta(days=1)),
        "year": (today - timedelta(days=365), today + timedelta(days=1)),
    }
    return ranges.get(range_str.lower())


def date_bucket(dt):
    now = datetime.utcnow()
    delta = now - dt
    if delta.days == 0:
        return "today"
    if delta.days == 1:
        return "yesterday"
    if delta.days < 7:
        return "this week"
    if delta.days < 30:
        return "this month"
    if delta.days < 365:
        return dt.strftime("%B %Y")
    return dt.strftime("%Y")
