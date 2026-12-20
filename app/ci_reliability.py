from collections import defaultdict
from dataclasses import dataclass

PASS = {"success"}
FAIL = {"failure", "timed_out"}
FLAKY_MIN_RUNS = 2
VERDICT_ORDER = {
    "flaky_on_retry": 0,
    "possible_flaky": 1,
    "fails_every_retry": 2,
    "no_evidence": 3,
}


@dataclass
class JobFinding:
    repo: str
    workflow: str
    job: str
    retried_runs: int
    inconsistent_runs: int
    always_failed_runs: int
    verdict: str
    evidence: str


def analyze_jobs(rows) -> list[JobFinding]:
    groups = defaultdict(list)
    for row in rows:
        key = (row["repo"], row["workflow_name"], row["job_name"], row["run_id"])
        groups[key].append((row["attempt"], row["conclusion"]))

    per_job = defaultdict(lambda: {"retried": 0, "inconsistent": 0, "always_failed": 0})
    for (repo, workflow, job, _run_id), attempts in groups.items():
        outcomes = [conclusion for _, conclusion in sorted(attempts)]
        usable = [c for c in outcomes if c in PASS or c in FAIL]
        if len(usable) < 2:
            continue
        stats = per_job[(repo, workflow, job)]
        stats["retried"] += 1
        has_pass = any(c in PASS for c in usable)
        has_fail = any(c in FAIL for c in usable)
        if has_pass and has_fail:
            stats["inconsistent"] += 1
        elif has_fail:
            stats["always_failed"] += 1

    findings = []
    for (repo, workflow, job), stats in per_job.items():
        retried = stats["retried"]
        inconsistent = stats["inconsistent"]
        always_failed = stats["always_failed"]
        if inconsistent >= FLAKY_MIN_RUNS:
            verdict = "flaky_on_retry"
            evidence = (
                f"In {inconsistent} of {retried} re-run run(s) this job both failed "
                "and passed on the same commit."
            )
        elif inconsistent == 1:
            verdict = "possible_flaky"
            evidence = (
                "In 1 re-run run this job both failed and passed on the same "
                "commit. One case is weak evidence."
            )
        elif always_failed == retried:
            verdict = "fails_every_retry"
            evidence = (
                f"Failed on every attempt in all {retried} re-run run(s), so it "
                "looks broken, not flaky."
            )
        else:
            verdict = "no_evidence"
            evidence = (
                "Re-runs were seen, but none show the job passing and failing"
                "on the same commit."
            )
        findings.append(
            JobFinding(
                repo=repo,
                workflow=workflow,
                job=job,
                retried_runs=retried,
                inconsistent_runs=inconsistent,
                always_failed_runs=always_failed,
                verdict=verdict,
                evidence=evidence,
            )
        )
    return sorted(
        findings,
        key = lambda f: (
            VERDICT_ORDER[f.verdict],
            -f.inconsistent_runs,
            f.repo,
            f.workflow,
            f.job,
        ),
    )