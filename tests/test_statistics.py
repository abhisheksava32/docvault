from docvault.utils.statistics import (
    mean, median, std_dev, percentile, moving_average,
    trend_direction, detect_outliers, frequency_distribution,
    correlation, running_total, growth_rate, weighted_average,
)


def test_mean():
    assert mean([1, 2, 3]) == 2.0
    assert mean([]) == 0.0


def test_median_odd():
    assert median([1, 3, 5]) == 3


def test_median_even():
    assert median([1, 2, 3, 4]) == 2.5


def test_median_empty():
    assert median([]) == 0.0


def test_std_dev():
    sd = std_dev([2, 4, 4, 4, 5, 5, 7, 9])
    assert abs(sd - 2.138) < 0.01


def test_std_dev_short():
    assert std_dev([5]) == 0.0


def test_percentile_50():
    assert percentile([1, 2, 3, 4, 5], 50) == 3.0


def test_percentile_empty():
    assert percentile([], 50) == 0.0


def test_moving_average():
    result = moving_average([10, 20, 30, 40, 50], window=3)
    assert len(result) == 5
    assert result[0] == 10.0


def test_moving_average_empty():
    assert moving_average([], 3) == []


def test_trend_increasing():
    assert trend_direction([10, 20, 30, 40, 50]) == "increasing"


def test_trend_decreasing():
    assert trend_direction([50, 40, 30, 20, 10]) == "decreasing"


def test_trend_stable():
    assert trend_direction([10, 10, 10]) == "stable"


def test_detect_outliers():
    values = [10, 11, 12, 10, 50, 11, 12]
    outliers = detect_outliers(values, threshold=2.0)
    assert any(o["value"] == 50 for o in outliers)


def test_no_outliers():
    assert detect_outliers([10, 10, 10]) == []


def test_frequency_distribution():
    values = list(range(1, 11))
    bins = frequency_distribution(values, bins=5)
    assert len(bins) == 5
    total = sum(b["count"] for b in bins)
    assert total == 10


def test_correlation_perfect():
    r = correlation([1, 2, 3], [2, 4, 6])
    assert abs(r - 1.0) < 0.01


def test_correlation_negative():
    r = correlation([1, 2, 3], [6, 4, 2])
    assert r < -0.9


def test_running_total():
    assert running_total([1, 2, 3]) == [1, 3, 6]
    assert running_total([]) == []


def test_growth_rate():
    assert growth_rate(100, 150) == 50.0
    assert growth_rate(100, 50) == -50.0
    assert growth_rate(0, 0) == 0.0


def test_weighted_average():
    assert weighted_average([10, 20], [1, 3]) == 17.5
    assert weighted_average([], []) == 0.0
