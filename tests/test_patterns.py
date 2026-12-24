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


def env_rows(python, failures, passes):
    return [row("failed", python=python)] * failures + [
        row("passed", python=python)
    ] * passes


def test_failures_concentrated_in_one_python_version_are_found():
    rows = env_rows("3.12", 12, 3) + env_rows("3.9", 1, 14)
    findings = find_environment_patterns(rows)
    assert len(findings) == 1
    assert findings[0].pattern == "environment"
    assert "3.12" in findings[0].summary


def test_similar_environments_give_no_finding():
    rows = env_rows("3.12", 4, 11) + env_rows("3.9", 5, 10)
    assert find_environment_patterns(rows) == []


def test_environment_with_too_few_runs_is_ignored():
    rows = env_rows("3.12", 3, 0) + env_rows("3.9", 0, 15)
    assert find_environment_patterns(rows) == []


def test_a_single_environment_gives_no_finding():
    assert find_environment_patterns(env_rows("3.9", 8, 7)) == []


def test_rows_without_environment_values_are_ignored():
    rows = [row("failed", python=None, os_name=None)] * 10
    assert find_environment_patterns(rows) == []


def test_operating_system_is_checked_too():
    rows =(
        [row("failed", os_name="Windows")] * 12
        + [row("passed", os_name="Windows")] * 3
        + [row("failed", os_name="Linux")] * 1
        + [row("passed", os_name="Linux")] * 14
    )
    findings = find_environment_patterns(rows)
    assert len(findings) == 1
    assert "Windows" in findings[0].summary


def test_analyze_patterns_combines_both_checks():
    rows = (
        [row("failed", "TimeoutError: timed out", python="3.12")] * 12
        + [row("passed", python="3.12")] * 3
        + [row("failed", "assert_x", python="3.9")] * 1
        + [row("passed", python="3.9")] * 14
    )
    kinds = [finding.pattern for finding in analyze_patterns(rows)]
    assert kinds == ["timeout", "environment"]