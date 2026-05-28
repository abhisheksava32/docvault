import time
from docvault.utils.profiler import Profiler, Timer, get_profiler


def test_record():
    p = Profiler()
    p.record("test_op", 10.5)
    p.record("test_op", 15.2)
    stats = p.get_stats("test_op")
    assert stats["calls"] == 2
    assert stats["avg_ms"] > 10


def test_time_it():
    p = Profiler()

    @p.time_it("my_func")
    def slow_func():
        time.sleep(0.01)
        return 42

    result = slow_func()
    assert result == 42
    stats = p.get_stats("my_func")
    assert stats["calls"] == 1
    assert stats["avg_ms"] >= 5


def test_timer_context():
    p = Profiler()
    with Timer("block", profiler=p) as t:
        time.sleep(0.01)
    assert t.elapsed_ms >= 5
    assert p.get_stats("block")["calls"] == 1


def test_reset():
    p = Profiler()
    p.record("a", 10)
    p.reset()
    assert p.get_stats("a") is None


def test_slowest():
    p = Profiler()
    p.record("fast", 1)
    p.record("slow", 100)
    p.record("medium", 50)
    slowest = p.get_slowest(2)
    assert slowest[0]["name"] == "slow"


def test_report():
    p = Profiler()
    p.record("op1", 10)
    p.record("op2", 20)
    report = p.report()
    assert "op1" in report
    assert "op2" in report


def test_empty_report():
    p = Profiler()
    assert "No profiling data" in p.report()


def test_global_profiler():
    p = get_profiler()
    assert p is not None
