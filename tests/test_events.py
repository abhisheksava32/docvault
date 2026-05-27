from docvault.core.events import EventBus, Event, EventType, ActivityTracker


def test_emit_and_handle():
    bus = EventBus()
    received = []
    bus.subscribe(EventType.DOC_CREATED, lambda e: received.append(e))
    bus.emit(Event(type=EventType.DOC_CREATED, data={"title": "Test"}))
    assert len(received) == 1
    assert received[0].data["title"] == "Test"


def test_wildcard_handler():
    bus = EventBus()
    received = []
    bus.subscribe("*", lambda e: received.append(e))
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.emit(Event(type=EventType.DOC_DELETED))
    assert len(received) == 2


def test_unsubscribe():
    bus = EventBus()
    received = []
    handler = lambda e: received.append(e)
    bus.subscribe(EventType.DOC_CREATED, handler)
    bus.unsubscribe(EventType.DOC_CREATED, handler)
    bus.emit(Event(type=EventType.DOC_CREATED))
    assert len(received) == 0


def test_history():
    bus = EventBus()
    for i in range(5):
        bus.emit(Event(type=EventType.DOC_CREATED, data={"i": i}))
    history = bus.get_history(limit=3)
    assert len(history) == 3


def test_history_by_type():
    bus = EventBus()
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.emit(Event(type=EventType.DOC_DELETED))
    bus.emit(Event(type=EventType.DOC_CREATED))
    history = bus.get_history(event_type=EventType.DOC_CREATED)
    assert len(history) == 2


def test_clear_history():
    bus = EventBus()
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.clear_history()
    assert len(bus.get_history()) == 0


def test_stats():
    bus = EventBus()
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.emit(Event(type=EventType.DOC_DELETED))
    stats = bus.get_stats()
    assert stats["total_events"] == 3


def test_activity_tracker():
    bus = EventBus()
    tracker = ActivityTracker(bus)
    bus.emit(Event(type=EventType.DOC_CREATED))
    bus.emit(Event(type=EventType.DOC_UPDATED))
    activity = tracker.get_daily_activity(days=1)
    assert len(activity) >= 1


def test_event_to_dict():
    e = Event(type=EventType.DOC_CREATED, data={"id": "abc"}, source="test")
    d = e.to_dict()
    assert d["type"] == "doc.created"
    assert d["data"]["id"] == "abc"
    assert d["source"] == "test"
