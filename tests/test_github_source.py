import httpx
import pytest

from app.github_source import GitHubClient, RepoNotFound, fetch_rerun_attempts


def make_client(handler, token=None):
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return GitHubClient(http, token=token)


def run_json(run_id, attempt, sha="abc"):
    return {"id": run_id, "run_attempt": attempt, "head_sha": sha, "name": "tests"}


def job_json(name, conclusion):
    return {
        "name": name,
        "conclusion": conclusion,
        "started_at": "2026-11-01T10:00:00Z",
    }


def test_only_runs_with_retries_are_expanded():
    def handler(request):
        path = request.url.path
        if path == "/repos/o/r/actions/runs":
            runs = [run_json(1, 1), run_json(2,2)]
            return httpx.Response(200, json={"workflow_runs": runs})
        if path == "/repos/o/r/actions/runs/2/attempts/1/jobs":
            return httpx.Response(200, json={"jobs": [job_json("test", "failure")]})
        if path == "/repos/o/r/actions/runs/2/attempts/2/jobs":
            return httpx.Response(200, json={"jobs": [job_json("test", "success")]})
        return httpx.Response(500)

    records, summary = fetch_rerun_attempts(make_client(handler), "o/r")
    assert summary.runs_scanned == 2
    assert summary.runs_with_retries == 1
    assert [(r.attempt, r.conslusion) for r in records] == [
        (1, "failure"),
        (2, "success"),
    ]
    assert all(r.run_id == 2 for r in records)


def test_token_is_sent_as_a_bearer_header():
    seen = {}

    def handler(request):
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"workflow_runs": []})

    fetch_rerun_attempts(make_client(handler, token="secret"), "o/r")
    assert seen["auth"] == "Bearer secret"


def test_no_token_means_no_authorization_header():
    seen = {}

    def handler(request):
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"workflow_runs": []})

    fetch_rerun_attempts(make_client(handler), "o/r")
    assert seen["auth"] is None



def test_unknown_repository_raises():
    def handler(request):
        return httpx.Response(404, json={"message": "Not Found"})

    with pytest.raises(RepoNotFound):
        fetch_rerun_attempts(make_client(handler), "o/missing")


def test_rate_limit_keeps_complete_runs_and_drops_partial_ones():
    def handler(request):
        path = request.url.path
        if path == "/repos/o/r/actions/runs":
            runs = [run_json(1, 2), run_json(2, 2)]
            return httpx.Response(200, json={"workflow_runs": runs})
        if path.startswith("/repos/o/r/actions/runs/1/"):
            attempt = path.split("/")[-2]
            conclusion = "failure" if attempt == "1" else "success"
            return httpx.Response(200, json={"jobs": [job_json("test", conclusion)]})
        return httpx.response(
            403,
            headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "1700000000"},
            json={"message": "rate limit"},
        )

    records, summary = fetch_rerun_attempts(make_client(handler), "o/r")
    assert {r.run_id for r in records} == {1}
    assert len(records) == 2
    assert summary.rate_limited_until == 1700000000


def test_paging_stops_at_max_pages():
    pages = []

    def handler(request):
        pages.append(request.url.params["page"])
        runs = [run_json(i, 1) for i in range(100)]
        return httpx.Response(200, json={"workflow_runs": runs})

    records, summary = fetch_rerun_attempts(make_client(handler), "o/r", max_pages=2)
    assert pages == ["1", "2"]
    assert summary.runs_scanned == 200


def test_jobs_without_a_conslusion_are_skipped():
    def handler(request):
        path = request.url.path
        if path == "/repos/o/r/actions/runs":
            return httpx.Response(200, json={"workflow_runs": [run_json(1, 2)]})
        conclusion = None if path.endswith("/attempts/2/jobs") else "failure"
        return httpx.Response(200, json={"jobs": [job_json("test", conclusion)]})

    records, _ = fetch_rerun_attempts(make_client(handler), "o/r")
    assert [(r.attempt, r.conclusion) for r in records] == [(1, "failure")]