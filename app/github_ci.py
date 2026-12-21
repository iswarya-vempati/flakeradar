import argparse
import os

import httpx

from app.ci_reliability import JobFinding, analyze_jobs
from app.db import connect, init_db
from app.github_source import (
    GitHubClient,
    RepoNotFound,
    ScanSummary,
    fetch_rerun_attempts,
)
from app.repository import add_ci_attempts, list_ci_attempts


def format_ci_report(
        repo: str, findings: list[JobFinding], summary: ScanSummary
) -> str:
    lines = [
        f"CI reliability for {repo}",
        f"Runs scanned: {summary.runs_scanned}; runs that were re-run: "
        f"{summary.runs_with_retries}; API requests used: {summary.requests_made}"
    ]
    if summary.rate_limited_until:
        lines.append("Stopped early: GitHub rate limited reached. Results are partial.")
    lines.append("")
    if not findings:
        lines.append(
            "No job was re-run in the runs scanned, so there is no evidence either way."
        )
    for number, finding in enumerate(findings, start=1):
        lines.append(
            f"{number}. [{finding.verdict.upper()}] {finding.workflow} / {finding.job}"
        )
        lines.append(
            f"   Re-run runs: {finding.retried_runs}; passed and failed on the "
            f"same commit: {finding.inconsistent_runs}; failed every attempt: "
            f"{finding.always_failed_runs}"
        )
        lines.append(f"   Evidence: {finding.evidence}")
    lines.append("")
    lines.append(
        "This is job-level evidence from public run history, not proof about "
        "individual tests. Re-runs also happen for reasons unrelated to flaky tests."
    )
    return "\n".join(lines)


def main() -> None:
    cli = argparse.ArgumentParser(
        description="Collect CI re-run history from a public GitHub repository"
    )
    cli.add_argument("repo", help="owner/name, for example pallets/flask")
    cli.add_argument("--db", default="flakeradar.db", help="database file")
    cli.add_argument(
        "--max-pages", type=int, default=1, help="pages of 100 runs to scan"
    )
    args = cli.parse_args()

    if args.repo.count("/") != 1:
        print("Please give the repository as owner/name.")
        return

    token = os.environ.get("FLAKERADAR_GITHUB_TOKEN")
    conn = connect(args.db)
    init_db(conn)
    with httpx.Client(timeout=30) as http:
        client = GitHubClient(http, token=token)
        try:
            records, summary = fetch_rerun_attempts(client, args.repo, args.max_pages)
        except RepoNotFound:
            print(f"Repository not found or not public: {args.repo}")
            return
    saved = add_ci_attempts(conn, records)
    findings = analyze_jobs(list_ci_attempts(conn, args.repo))
    print(format_ci_report(args.repo, findings, summary))
    print(f"New attempts saved: {saved}")


if __name__ == "__main__":
    main()