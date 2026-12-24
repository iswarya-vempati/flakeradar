from app.patterns import (
    analyze_patterns,
    find_environment_patterns,
    find_timeout_pattern,
)


def row(outcome, message=None, python="3.9", os_name="Windows"):
    return {
        "outcome": outcome,
        "message": message,
        "python_version": python,
        "os": os_name,
    }


def test_timeout_messages_are_detected():
    rows = [row("failed", "TimeoutError: operation timed out")] * 3
    rows += [row("passed")] * 5
    finding = find_timeout_pattern(rows)
    assert finding.pattern == "timeout"
    assert "3 of 3 failures" in finding.evidence


def test_a_single_timeout_is_not_enough():
    rows = [row("failed", "timed out")] + [row("failed", "assert 1 == 2")] * 3
    assert find_timeout_pattern(rows) is None


def test_timeouts_must_be_a_large_share_of_failures():
    rows = [row("failed", "timeout")] * 2 + [row("failed", "assert 1 == 2")] * 5
    assert find_timeout_pattern(rows) is None


def test_no_failures_means_no_pattern():
    assert find_timeout_pattern([row("passed")] * 5) is None


def test_missing_message_is_handled():
    rows = [row("failed", None)] * 4
    assert find_timeout_pattern(rows) is None