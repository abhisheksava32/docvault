from datetime import datetime
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum


class EventType(str, Enum):
    DOC_CREATED = "doc.created"
    DOC_UPDATED = "doc.updated"
    DOC_DELETED = "doc.deleted"
    DOC_PUBLISHED = "doc.published"
    DOC_ARCHIVED = "doc.archived"
    TAG_ADDED = "tag.added"
    TAG_REMOVED = "tag.removed"
    SEARCH_PERFORMED = "search.performed"
    BACKUP_CREATED = "backup.created"
    IMPORT_COMPLETED = "import.completed"
    EXPORT_COMPLETED = "export.completed"


@dataclass
class Event:
    type: EventType
    timestamp: datetime = field(default_factory=datetime.utcnow)
    data: dict = field(default_factory=dict)
    source: str = ""

    def to_dict(self):
        return {
            "type": self.type.value,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
            "source": self.source,
        }


class EventBus:
    def __init__(self, max_history=500):
        self._handlers = defaultdict(list)
        self._history = []
        self._max_history = max_history

    def subscribe(self, event_type, handler):
        self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type, handler):
        if event_type in self._handlers:
            self._handlers[event_type] = [
                h for h in self._handlers[event_type] if h != handler
            ]

    def emit(self, event):
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        handlers = self._handlers.get(event.type, [])
        handlers += self._handlers.get("*", [])

        for handler in handlers:
            try:
                handler(event)
            except Exception:
                pass

    def get_history(self, event_type=None, limit=50):
        events = self._history
        if event_type:
            events = [e for e in events if e.type == event_type]
        return [e.to_dict() for e in events[-limit:]]

    def clear_history(self):
        self._history.clear()

    def get_stats(self):
        counts = defaultdict(int)
        for event in self._history:
            counts[event.type.value] += 1
        return {
            "total_events": len(self._history),
            "by_type": dict(counts),
            "handler_count": sum(len(h) for h in self._handlers.values()),
        }


class ActivityTracker:
    def __init__(self, event_bus):
        self.bus = event_bus
        self._daily_counts = defaultdict(lambda: defaultdict(int))
        self.bus.subscribe("*", self._track)

    def _track(self, event):
        day = event.timestamp.strftime("%Y-%m-%d")
        self._daily_counts[day][event.type.value] += 1

    def get_daily_activity(self, days=30):
        from datetime import timedelta
        now = datetime.utcnow()
        result = []
        for i in range(days):
            day = (now - timedelta(days=i)).strftime("%Y-%m-%d")
            counts = dict(self._daily_counts.get(day, {}))
            total = sum(counts.values())
            result.append({"date": day, "total": total, "breakdown": counts})
        result.reverse()
        return result

    def get_most_active_days(self, limit=5):
        ranked = sorted(
            self._daily_counts.items(),
            key=lambda x: sum(x[1].values()),
            reverse=True,
        )
        return [
            {"date": day, "total": sum(counts.values()), "breakdown": dict(counts)}
            for day, counts in ranked[:limit]
        ]
