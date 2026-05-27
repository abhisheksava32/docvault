import os
import json
import time
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ScheduledTask:
    id: str
    name: str
    task_type: str
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    scheduled_at: datetime = field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str = ""
    result: dict = field(default_factory=dict)
    retry_count: int = 0
    max_retries: int = 3
    config: dict = field(default_factory=dict)

    @property
    def duration_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        end = self.completed_at or datetime.utcnow()
        return (end - self.started_at).total_seconds()

    @property
    def is_retriable(self) -> bool:
        return self.status == TaskStatus.FAILED and self.retry_count < self.max_retries

    def to_dict(self):
        return {
            "id": self.id, "name": self.name, "type": self.task_type,
            "status": self.status.value, "priority": self.priority.value,
            "scheduled_at": self.scheduled_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_seconds": round(self.duration_seconds, 2),
            "retry_count": self.retry_count,
            "error": self.error_message,
        }


class TaskQueue:
    def __init__(self):
        self._tasks = {}
        self._queue = []
        self._history = []
        self._handlers = {}
        self._max_history = 500

    def register_handler(self, task_type, handler):
        self._handlers[task_type] = handler

    def submit(self, task):
        self._tasks[task.id] = task
        priority_order = {
            TaskPriority.CRITICAL: 0,
            TaskPriority.HIGH: 1,
            TaskPriority.NORMAL: 2,
            TaskPriority.LOW: 3,
        }
        self._queue.append(task)
        self._queue.sort(key=lambda t: (priority_order.get(t.priority, 2), t.scheduled_at))
        return task.id

    def cancel(self, task_id):
        task = self._tasks.get(task_id)
        if task and task.status == TaskStatus.PENDING:
            task.status = TaskStatus.CANCELLED
            self._queue = [t for t in self._queue if t.id != task_id]
            return True
        return False

    def process_next(self):
        if not self._queue:
            return None

        task = self._queue.pop(0)
        handler = self._handlers.get(task.task_type)

        if not handler:
            task.status = TaskStatus.FAILED
            task.error_message = f"No handler for type: {task.task_type}"
            self._record_completion(task)
            return task

        task.status = TaskStatus.RUNNING
        task.started_at = datetime.utcnow()

        try:
            result = handler(task)
            task.status = TaskStatus.COMPLETED
            task.result = result or {}
            task.completed_at = datetime.utcnow()
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.utcnow()
            task.retry_count += 1

            if task.is_retriable:
                task.status = TaskStatus.PENDING
                task.scheduled_at = datetime.utcnow() + timedelta(
                    seconds=min(60 * (2 ** task.retry_count), 3600)
                )
                self._queue.append(task)
                self._queue.sort(key=lambda t: t.scheduled_at)

        self._record_completion(task)
        return task

    def process_all(self, max_tasks=100):
        processed = 0
        results = []
        while self._queue and processed < max_tasks:
            result = self.process_next()
            if result:
                results.append(result)
                processed += 1
        return results

    def get_task(self, task_id):
        task = self._tasks.get(task_id)
        return task.to_dict() if task else None

    def get_pending(self):
        return [t.to_dict() for t in self._queue]

    def get_history(self, limit=50, task_type=None):
        history = self._history
        if task_type:
            history = [h for h in history if h["type"] == task_type]
        return history[-limit:]

    def get_stats(self):
        status_counts = defaultdict(int)
        type_counts = defaultdict(int)
        total_duration = 0
        completed_count = 0

        for task in self._tasks.values():
            status_counts[task.status.value] += 1
            type_counts[task.task_type] += 1
            if task.status == TaskStatus.COMPLETED:
                total_duration += task.duration_seconds
                completed_count += 1

        return {
            "total_tasks": len(self._tasks),
            "pending": len(self._queue),
            "by_status": dict(status_counts),
            "by_type": dict(type_counts),
            "avg_duration": round(total_duration / max(completed_count, 1), 2),
            "total_retries": sum(t.retry_count for t in self._tasks.values()),
        }

    def _record_completion(self, task):
        if task.status in (TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED):
            self._history.append(task.to_dict())
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

    def clear_completed(self):
        completed_ids = [
            tid for tid, task in self._tasks.items()
            if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED)
        ]
        for tid in completed_ids:
            del self._tasks[tid]
        return len(completed_ids)


def create_reindex_task(config=None):
    import uuid
    return ScheduledTask(
        id=uuid.uuid4().hex[:12],
        name="Reindex search",
        task_type="reindex",
        priority=TaskPriority.NORMAL,
        config=config or {},
    )


def create_backup_task(label="auto", config=None):
    import uuid
    return ScheduledTask(
        id=uuid.uuid4().hex[:12],
        name=f"Backup: {label}",
        task_type="backup",
        priority=TaskPriority.HIGH,
        config={"label": label, **(config or {})},
    )


def create_cleanup_task(days=90, config=None):
    import uuid
    return ScheduledTask(
        id=uuid.uuid4().hex[:12],
        name=f"Cleanup old data ({days}d)",
        task_type="cleanup",
        priority=TaskPriority.LOW,
        config={"days": days, **(config or {})},
    )


def create_analytics_task(config=None):
    import uuid
    return ScheduledTask(
        id=uuid.uuid4().hex[:12],
        name="Generate analytics report",
        task_type="analytics",
        priority=TaskPriority.NORMAL,
        config=config or {},
    )
