import pytest
from datetime import datetime, timedelta
from docvault.core.scheduler import (
    ScheduledTask, TaskStatus, TaskPriority, TaskQueue,
    create_reindex_task, create_backup_task, create_cleanup_task,
)


def _make_task(name="test", task_type="test", priority=TaskPriority.NORMAL):
    return ScheduledTask(id=f"t_{name}", name=name, task_type=task_type, priority=priority)


class TestScheduledTask:
    def test_defaults(self):
        t = _make_task()
        assert t.status == TaskStatus.PENDING
        assert t.priority == TaskPriority.NORMAL
        assert t.retry_count == 0

    def test_duration(self):
        t = _make_task()
        t.started_at = datetime.utcnow() - timedelta(seconds=10)
        assert t.duration_seconds >= 9

    def test_retriable(self):
        t = _make_task()
        t.status = TaskStatus.FAILED
        t.retry_count = 1
        t.max_retries = 3
        assert t.is_retriable

    def test_not_retriable(self):
        t = _make_task()
        t.status = TaskStatus.FAILED
        t.retry_count = 3
        t.max_retries = 3
        assert not t.is_retriable

    def test_to_dict(self):
        t = _make_task()
        d = t.to_dict()
        assert d["status"] == "pending"
        assert d["name"] == "test"


class TestTaskQueue:
    def test_submit(self):
        q = TaskQueue()
        t = _make_task()
        q.submit(t)
        assert len(q.get_pending()) == 1

    def test_priority_ordering(self):
        q = TaskQueue()
        q.submit(_make_task("low", priority=TaskPriority.LOW))
        q.submit(_make_task("high", priority=TaskPriority.HIGH))
        q.submit(_make_task("critical", priority=TaskPriority.CRITICAL))
        pending = q.get_pending()
        assert pending[0]["name"] == "critical"
        assert pending[1]["name"] == "high"

    def test_process_with_handler(self):
        q = TaskQueue()
        q.register_handler("test", lambda t: {"ok": True})
        t = _make_task()
        q.submit(t)
        result = q.process_next()
        assert result.status == TaskStatus.COMPLETED

    def test_process_no_handler(self):
        q = TaskQueue()
        q.submit(_make_task(task_type="unknown"))
        result = q.process_next()
        assert result.status == TaskStatus.FAILED

    def test_process_handler_error(self):
        q = TaskQueue()
        def failing_handler(t):
            raise ValueError("oops")
        q.register_handler("test", failing_handler)
        t = _make_task()
        q.submit(t)
        result = q.process_next()
        assert result.retry_count >= 1

    def test_cancel(self):
        q = TaskQueue()
        t = _make_task()
        q.submit(t)
        assert q.cancel(t.id)
        assert len(q.get_pending()) == 0

    def test_cancel_nonexistent(self):
        q = TaskQueue()
        assert not q.cancel("fake_id")

    def test_process_all(self):
        q = TaskQueue()
        q.register_handler("test", lambda t: {})
        for i in range(5):
            q.submit(_make_task(f"task_{i}"))
        results = q.process_all()
        assert len(results) == 5

    def test_history(self):
        q = TaskQueue()
        q.register_handler("test", lambda t: {})
        q.submit(_make_task("history_test"))
        q.process_next()
        history = q.get_history()
        assert len(history) >= 1

    def test_stats(self):
        q = TaskQueue()
        q.register_handler("test", lambda t: {})
        q.submit(_make_task())
        q.process_next()
        stats = q.get_stats()
        assert stats["total_tasks"] >= 1
        assert "by_status" in stats

    def test_clear_completed(self):
        q = TaskQueue()
        q.register_handler("test", lambda t: {})
        for i in range(3):
            q.submit(_make_task(f"clear_{i}"))
        q.process_all()
        cleared = q.clear_completed()
        assert cleared == 3

    def test_get_task(self):
        q = TaskQueue()
        t = _make_task()
        q.submit(t)
        retrieved = q.get_task(t.id)
        assert retrieved is not None
        assert retrieved["name"] == "test"


class TestTaskFactories:
    def test_reindex_task(self):
        t = create_reindex_task()
        assert t.task_type == "reindex"
        assert len(t.id) == 12

    def test_backup_task(self):
        t = create_backup_task("manual")
        assert t.task_type == "backup"
        assert t.priority == TaskPriority.HIGH

    def test_cleanup_task(self):
        t = create_cleanup_task(days=30)
        assert t.config["days"] == 30
        assert t.priority == TaskPriority.LOW
