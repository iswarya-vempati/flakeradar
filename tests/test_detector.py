import pytest

from app.db import connect, init_db
from app.detector import analyze, analyze_all
from app.models import CaseResult
from app.repository import add_results, add_run


def make_conn():
    conn = connect(":memory:")
    init_db(conn)
    return conn


def row(outcome, commit="a1", python="3.9", os_name="Windows"):
    return {
        "outcome": outcome,
        "commit_sha": commit,
        "python_version": python,
        "os": os_name,
    }


def test_same_conditions_different_results_is_flaky():
    rows = [row("passed"), row("failed"), row("passed"), row("passed"), row("failed")]
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.verdict == "flaky"
    assert finding.inconsistent_groups == 1
    assert finding.failures == 2


def test_different_environments_are_not_counted_as_same_conditions():
    rows = [
        row("passed", python="3.9"),
        row("passed", python="3.9"),
        row("passed", python="3.9"),
        row("failed", python="3.10"),
        row("failed", python="3.10"),
    ]
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.inconsistent_groups == 0
    assert finding.verdict != "flaky"


def test_all_passes_is_stable():
    finding = analyze("tests.test_a::test_x", [row("passed")] * 6)
    assert finding.verdict == "stable"


def test_all_failures_is_always_failing():
    finding = analyze("tests.test_a::test_x", [row("failed")] * 6)
    assert finding.verdict == "always_failing"


def test_fixed_by_a_later_commit_is_changed_once():
    rows = [row("failed", commit="a1")] + [row("passed", commit="b2")] * 5
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.verdict == "changed_once"
    assert finding.transitions == 1


def test_alternating_across_commits_is_suspicious():
    rows = [
        row("passed", commit="a1"),
        row("failed", commit="b2"),
        row("passed", commit="c3"),
        row("failed", commit="d4"),
        row("passed", commit="e5"),
    ]
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.verdict == "suspicious"
    assert finding.transitions == 4


def test_few_runs_is_not_enough_data():
    finding = analyze("tests.test_a::test_x", [row("passed"), row("passed")])
    assert finding.verdict == "not_enough_data"


def test_skipped_runs_are_ignored():
    rows = [row("passed")] * 3 + [row("skipped")] * 2
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.runs == 3
    assert finding.verdict == "not_enough_data"


def test_errors_count_as_failures():
    finding = analyze("tests.test_a::test_x", [row("error")] * 5)
    assert finding.verdict == "always_failing"


def test_analyze_all_ranks_flaky_first():
    conn = make_conn()
    flaky_outcomes = ["passed", "failed", "passed", "failed", "passed"]
    for outcome in flaky_outcomes:
        run_id = add_run(conn, commit_sha="a1")
        add_results(
            conn,
            run_id,
            [
                CaseResult("tests.test_a", "test_stable", "passed", 0.01),
                CaseResult("tests.test_a", "test_flaky", outcome, 0.01),
            ],
        )
    findings = analyze_all(conn)
    assert [f.verdict for f in findings] == ["flaky", "stable"]
    assert findings[0].test_id == "tests.test_a::test_flaky"


def test_finding_reports_failure_rate_and_range():
    rows = [row("failed")] * 2 + [row("passed")] * 3
    finding = analyze("tests.test_a::test_x", rows)
    assert finding.failure_rate == pytest.approx(0.4)
    assert finding.rate_low < 0.4 < finding.rate_high
    assert finding.confidence == "low"


def test_confidence_grows_with_more_runs():
    few = analyze("t::x", [row("failed")] * 3 + [row("passed")] * 7)
    many = analyze("t::x", [row("failed")] * 12 + [row("passed")] * 28)
    assert few.confidence == "medium"
    assert many.confidence == "high"


def test_trend_is_included_when_history_is_long_enough():
    outcomes = ["passed"] * 10 + ["failed"] * 5 + ["passed"] * 5
    finding = analyze("t::x", [row(outcome) for outcome in outcomes])
    assert finding.trend == "worsening"


def test_no_runs_gives_a_full_range():
    finding = analyze("t::x", [row("skipped")] * 3)
    assert (finding.rate_low, finding.rate_high) == (0.0, 1.0)
    assert finding.confidence == "low"


def test_raning_prefers_strong_evidence_over_raw_failure_count():
    conn = make_conn()
    outcomes_a = ["failed"] * 6 + ["passed"] * 54
    outcomes_b = ["failed"] * 4 + ["passed"] * 4
    for index in range(60):
        run_id = add_run(conn, commit_sha="a1")
        cases = [CaseResult("t", "test_a", outcomes_a[index], 0.01)]
        if index < 8:
            cases.append(CaseResult("t", "test_b", outcomes_b[index], 0.01))
        add_results(conn, run_id, cases)
    findings = analyze_all(conn)
    assert [f.test_id for f in findings] == ["t::test_b", "t::test_a"]


def test_finding_includes_timeout_pattern():
    timeouts = [dict(row("failed"), message="TimeoutError: timed out")] * 3
    finding = analyze("t::x", timeouts + [row("passed")] * 4)
    assert [p.pattern for p in finding.patterns] == ["timeout"]


def test_finding_without_patterns_has_an_empty_list():
    finding = analyze("t::x", [row("passed")] * 6)
    assert finding.patterns == []