from app.ci_reliability import analyze_jobs


def row(run_id, attempt, conclusion, job="test", workflow="tests", repo="o/r"):
    return {
        "repo": repo,
        "workflow_name": workflow,
        "job_name": job,
        "run_id": run_id,
        "attempt": attempt,
        "conclusion": conclusion,
    }


def test_fail_then_pass_in_two_runs_is_flaky_on_retry():
    rows = [
        row(1, 1, "failure"),
        row(1, 2, "success"),
        row(2, 1, "failure"),
        row(2, 2, "success"),
    ]
    finding = analyze_jobs(rows)[0]
    assert finding.verdict == "flaky_on_retry"
    assert finding.retried_runs == 2
    assert finding.inconsistent_runs == 2


def test_one_case_is_only_possible_flaky():
    rows = [row(1, 1, "failure"), row(1, 2, "success")]
    assert analyze_jobs(rows)[0].verdict == "possible_flaky"


def test_failing_every_attempt_is_not_flaky():
    rows = [
        row(1, 1, "failure"),
        row(1, 2, "failure"),
        row(2, 1, "failure"),
        row(2, 2, "failure"),
    ]  
    finding = analyze_jobs(rows)[0]
    assert finding.verdict == "fails_every_retry"
    assert finding.inconsistent_runs == 0
    assert finding.always_failed_runs == 2


def test_runs_without_retries_are_ignored():
    assert analyze_jobs([row(1, 1, "failure")]) == []


def test_cancelled_attempts_do_not_count():
    rows = [row(1, 1, "cancelled"), row(1, 2, "success")]
    assert analyze_jobs(rows) == []


def test_jobs_are_kept_separate():
    rows = [
        row(1, 1, "failure", job="lint"),
        row(1, 2, "success", job="lint"),
        row(1, 1, "success", job="unit"),
        row(1, 2, "success", job="unit"),
    ]
    findings = analyze_jobs(rows)
    assert [(f.job, f.verdict) for f in findings] == [
        ("lint", "possible_flaky"),
        ("unit", "no_evidence"),
    ]