from dataclasses import dataclass
from typing import Optional

import httpx

API_ROOT = "https://api.github.com"
PER_PAGE = 100


class GitHubError(Exception):
    pass


class RepoNotFound(GitHubError):
    pass


class RateLimited(GitHubError):
    def __init__(self, reset_at: Optional[int]):
        super().__init__("GitHub rate limit reached")
        self.reset_at = reset_at


@dataclass
class AttemptRecord:
    repo: str
    run_id: int
    attempt: int
    workflow_name: str
    head_sha: str
    job_name: str
    conclusion: str
    started_at: str


@dataclass
class ScanSummary:
    runs_scanned: int = 0
    runs_with_retries: int = 0
    requests_made: int = 0
    rate_limited_until: Optional[int] = None


class GitHubClient:
    def __init__(self, http: httpx.Client, token: Optional[str] = None):
        self.http = http
        self.token = token
        self.requests_made = 0

    def get(self, path: str, params: Optional[dict] = None) -> dict:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "flakeradar-learning-project",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        response = self.http.get(API_ROOT + path, params=params, headers=headers)
        self.requests_made += 1
        if response.status_code == 404:
            raise RepoNotFound(path)
        limited = response.headers.get("x-ratelimit-remaining") == "0"
        if response.status_code in (403, 429) and limited:
            reset = response.headers.get("x-ratelimit-reset")
            raise RateLimited(int(reset) if reset else None)
        response.raise_for_status()
        return response.json()


def fetch_attempt_jobs(
    client: GitHubClient, repo: str, run: dict, attempt: int
) -> list[AttemptRecord]:
    data = client.get(
        f"/repos/{repo}/actions/runs/{run['id']}/attempts/{attempt}/jobs",
        {"per_page": PER_PAGE},
    )
    records = []
    for job in data.get("jobs", []):
        if job.get("conclusion") is None:
            continue
        records.append(
            AttemptRecord(
                repo=repo,
                run_id=run["id"],
                attempt=attempt,
                workflow_name=run.get("name") or "",
                head_sha=run["head_sha"],
                job_name=job["name"],
                conclusion=job["conclusion"],
                started_at=job.get("started_at") or "",
            )
        )
    return records


def fetch_rerun_attempts(
        client: GitHubClient, repo: str, max_pages: int = 1
) -> tuple[list[AttemptRecord], ScanSummary]:
    summary = ScanSummary()
    records: list[AttemptRecord] = []
    try:
        for page in range(1, max_pages + 1):
            data = client.get(
                f"/repos/{repo}/actions/runs",
                {"status": "completed", "per_page": PER_PAGE, "page": page},
            )
            runs = data.get("workflow_runs", [])
            summary.runs_scanned += len(runs)
            for run in runs:
                attempts = run.get("run-attempt") or 1
                if attempts <= 1:
                    continue
                summary.runs_with_retries += 1
                run_records = []
                for attempt in range(1, attempt + 1):
                    run_records.extend(fetch_attempt_jobs(client, repo, run, attempt))
                records.extend(run_records)
            if len(runs) < PER_PAGE:
                break
    except RateLimited as exc:
        summary.rate_limited_until = exc.reset_at
    summary.requests_made = client.requests_made
    return records, summary