from app.ci_reliability import JobFinding
from app.github_ci import format_ci_report
from app.github_source import ScanSummary


def test_report_lists_findings_and_the_caveat():
    finding = JobFinding("o/r", "tests", "unit", 3, 2, 0, "flaky_on_retry", "evidence text")
    summary = ScanSummary(runs_scanned=100, runs_with_retries=3, requests_made=10)
    text = format_ci_report("o/r", [finding], summary)
    assert "[FLAKY_ON_RETRY] tests / unit" in text
    assert "Runs scanned: 100" in text
    assert "not proof" in text


def test_report_says_so_when_nothing_was_re_run():
    summary = ScanSummary(runs_scanned=100, runs_with_retries=0, requests_made=1)
    text = format_ci_report("o/r", [], summary)
    assert "no evidence either way" in text


def test_report_warns_when_rate_limited():
    summary = ScanSummary(rate_limited_until=1700000000)
    text = format_ci_report("o/r", [], summary)
    assert "partial" in text