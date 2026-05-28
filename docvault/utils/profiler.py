import time
import functools
from collections import defaultdict
from datetime import datetime


class Profiler:
    def __init__(self):
        self._timings = defaultdict(list)
        self._call_counts = defaultdict(int)

    def time_it(self, name):
        def decorator(fn):
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                start = time.time()
                try:
                    result = fn(*args, **kwargs)
                    elapsed = (time.time() - start) * 1000
                    self._timings[name].append(elapsed)
                    self._call_counts[name] += 1
                    return result
                except Exception:
                    elapsed = (time.time() - start) * 1000
                    self._timings[name].append(elapsed)
                    self._call_counts[name] += 1
                    raise
            return wrapper
        return decorator

    def record(self, name, duration_ms):
        self._timings[name].append(duration_ms)
        self._call_counts[name] += 1

    def get_stats(self, name=None):
        if name:
            times = self._timings.get(name, [])
            if not times:
                return None
            return self._compute_stats(name, times)

        results = {}
        for n, times in self._timings.items():
            results[n] = self._compute_stats(n, times)
        return results

    def _compute_stats(self, name, times):
        if not times:
            return {"name": name, "calls": 0}
        sorted_t = sorted(times)
        n = len(sorted_t)
        return {
            "name": name,
            "calls": self._call_counts[name],
            "total_ms": round(sum(sorted_t), 2),
            "avg_ms": round(sum(sorted_t) / n, 2),
            "min_ms": round(sorted_t[0], 2),
            "max_ms": round(sorted_t[-1], 2),
            "median_ms": round(sorted_t[n // 2], 2),
            "p95_ms": round(sorted_t[int(n * 0.95)], 2) if n >= 20 else None,
        }

    def get_slowest(self, limit=5):
        stats = self.get_stats()
        if not stats:
            return []
        return sorted(stats.values(), key=lambda s: s.get("avg_ms", 0), reverse=True)[:limit]

    def reset(self):
        self._timings.clear()
        self._call_counts.clear()

    def report(self):
        stats = self.get_stats()
        if not stats:
            return "No profiling data"

        lines = ["Performance Report", "=" * 50]
        for name, s in sorted(stats.items(), key=lambda x: x[1].get("total_ms", 0), reverse=True):
            lines.append(
                f"  {name}: {s['calls']} calls, "
                f"avg {s['avg_ms']:.1f}ms, "
                f"total {s['total_ms']:.1f}ms"
            )
        return "\n".join(lines)


class Timer:
    def __init__(self, name="", profiler=None):
        self.name = name
        self.profiler = profiler
        self._start = None
        self.elapsed_ms = 0

    def __enter__(self):
        self._start = time.time()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = (time.time() - self._start) * 1000
        if self.profiler and self.name:
            self.profiler.record(self.name, self.elapsed_ms)


_global_profiler = Profiler()


def get_profiler():
    return _global_profiler


def profile(name):
    return _global_profiler.time_it(name)


def benchmark(fn, iterations=100, warmup=5):
    for _ in range(warmup):
        fn()

    times = []
    for _ in range(iterations):
        start = time.time()
        fn()
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)

    sorted_t = sorted(times)
    n = len(sorted_t)
    return {
        "iterations": iterations,
        "total_ms": round(sum(sorted_t), 2),
        "avg_ms": round(sum(sorted_t) / n, 2),
        "min_ms": round(sorted_t[0], 4),
        "max_ms": round(sorted_t[-1], 2),
        "median_ms": round(sorted_t[n // 2], 4),
        "p95_ms": round(sorted_t[int(n * 0.95)], 4) if n >= 20 else None,
        "p99_ms": round(sorted_t[int(n * 0.99)], 4) if n >= 100 else None,
        "std_dev_ms": round(
            (sum((t - sum(sorted_t) / n) ** 2 for t in sorted_t) / n) ** 0.5, 4
        ),
    }


def compare_benchmarks(fns, iterations=100):
    results = {}
    for name, fn in fns.items():
        results[name] = benchmark(fn, iterations)

    fastest = min(results.items(), key=lambda x: x[1]["avg_ms"])
    for name, data in results.items():
        data["relative"] = round(data["avg_ms"] / fastest[1]["avg_ms"], 2)

    return {
        "results": results,
        "fastest": fastest[0],
        "iterations": iterations,
    }
