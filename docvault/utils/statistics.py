import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta


def mean(values):
    if not values:
        return 0.0
    return sum(values) / len(values)


def median(values):
    if not values:
        return 0.0
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2 == 0:
        return (s[mid - 1] + s[mid]) / 2
    return s[mid]


def std_dev(values):
    if len(values) < 2:
        return 0.0
    avg = mean(values)
    variance = sum((x - avg) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def percentile(values, p):
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] * (c - k) + s[c] * (k - f)


def moving_average(values, window=7):
    if not values or window <= 0:
        return []
    result = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        w = values[start:i + 1]
        result.append(round(sum(w) / len(w), 2))
    return result


def trend_direction(values):
    if len(values) < 2:
        return "stable"
    n = len(values)
    x_mean = (n - 1) / 2
    y_mean = mean(values)
    num = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
    den = sum((i - x_mean) ** 2 for i in range(n))
    slope = num / den if den != 0 else 0
    if abs(slope) < 0.01:
        return "stable"
    return "increasing" if slope > 0 else "decreasing"


def detect_outliers(values, threshold=2.0):
    if len(values) < 3:
        return []
    avg = mean(values)
    sd = std_dev(values)
    if sd == 0:
        return []
    return [
        {"index": i, "value": v, "z_score": round(abs(v - avg) / sd, 2)}
        for i, v in enumerate(values)
        if abs(v - avg) / sd > threshold
    ]


def frequency_distribution(values, bins=5):
    if not values:
        return []
    mn, mx = min(values), max(values)
    if mn == mx:
        return [{"start": mn, "end": mx, "count": len(values)}]
    width = (mx - mn) / bins
    result = []
    for i in range(bins):
        start = mn + i * width
        end = mn + (i + 1) * width
        count = sum(1 for v in values if start <= v < end)
        if i == bins - 1:
            count = sum(1 for v in values if start <= v <= end)
        result.append({"start": round(start, 2), "end": round(end, 2), "count": count})
    return result


def correlation(x_values, y_values):
    if len(x_values) != len(y_values) or len(x_values) < 2:
        return 0.0
    x_mean = mean(x_values)
    y_mean = mean(y_values)
    num = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, y_values))
    den_x = math.sqrt(sum((x - x_mean) ** 2 for x in x_values))
    den_y = math.sqrt(sum((y - y_mean) ** 2 for y in y_values))
    if den_x == 0 or den_y == 0:
        return 0.0
    return round(num / (den_x * den_y), 4)


def running_total(values):
    total = 0
    result = []
    for v in values:
        total += v
        result.append(total)
    return result


def growth_rate(old_value, new_value):
    if old_value == 0:
        return 0.0 if new_value == 0 else float('inf')
    return round((new_value - old_value) / abs(old_value) * 100, 2)


def weighted_average(values, weights):
    if not values or not weights or len(values) != len(weights):
        return 0.0
    total_weight = sum(weights)
    if total_weight == 0:
        return 0.0
    return sum(v * w for v, w in zip(values, weights)) / total_weight
