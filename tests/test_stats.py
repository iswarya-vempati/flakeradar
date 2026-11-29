import pytest

from app.stats import confidence_label, trend, wilson_interval


def test_no_data_means_anything_is_possible():
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_known_range_for_one_failure_in_three_runs():
    low, high = wilson_interval(1, 3)
    assert low == pytest.approx(0.0615, abs=0.005)
    assert high == pytest.approx(0.7923, abs=0.005)


def test_more_runs_gives_a_narrower_range():
    low_few, high_few = wilson_interval(1, 3)
    low_many, high_many = wilson_interval(10, 30)
    assert (high_many - low_many) < (high_few - low_few)


def test_no_failures_still_leaves_some_uncertainity():
    low, high = wilson_interval(0, 5)
    assert low == pytest.approx(0.0, abs=1e-9)
    assert 0.0 < high < 1.0


def test_all_failures_still_leaves_some_uncertainity():
    low, high = wilson_interval(0, 5)
    assert high == pytest.approx(1.0, abs=1e-9)
    assert 0.0 < low < 1.0


def test_range_contains_the_observed_rate():
    low, high = wilson_interval(3, 10)
    assert low <= 0.3 <= high


def test_confidence_labels():
    assert confidence_label(0.20) == "high"
    assert confidence_label(0.40) == "medium"
    assert confidence_label(0.80) == "low"


def test_trend_is_unknown_with_too_little_history():
    assert trend([True, False] * 5) == "unknown"


def test_trend_worsening():
    flags = [False] * 10 + [True] * 5 + [False] * 5
    assert trend(flags) == "worsening"


def test_trend_improving():
    flags = [True] * 5 + [False] * 5 + [False] * 10
    assert trend(flags) == "improving"


def test_trend_steady():
    assert trend([True, False] * 10) == "steady"