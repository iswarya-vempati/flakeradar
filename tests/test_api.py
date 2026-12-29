import pytest
from fastapi.testclient import TestClient

from app.db import connect, init_db
from app.main import app, get_conn
from app.models import CaseResult
from app.repository import add_results, add_run
from app.ratelimit import limiter

client = TestClient(app)


@pytest.fixture
def conn():
    connection = connect(":memory:")
    init_db(connection)
    app.dependency_overrides[get_conn] = lambda: connection
    yield connection
    app.dependency_overrides.clear()


def seed(conn):
    for outcome in ["passed", "failed", "passed", "failed", "passed"]:
        run_id = add_run(
            conn, commit_sha="a1", python_version="3.9", os_name="Windows"
        )
        add_results(
            conn,
            run_id,
            [
                CaseResult("tests.test_a", "test_stable", "passed", 0.01),
                CaseResult("tests.test_a", "test_flaky", outcome, 0.01),
            ],
        )


def test_list_tests_puts_flaky_first(conn):
    seed(conn)
    response = client.get("/tests")
    assert response.status_code == 200
    data = response.json()
    assert [item["verdict"] for item in data] == ["flaky", "stable"]
    assert data[0]["test_id"] == "tests.test_a::test_flaky"


def test_filter_by_verdict(conn):
    seed(conn)
    data = client.get("/tests", params={"verdict": "stable"}).json()
    assert [item["test_id"] for item in data] == ["tests.test_a::test_stable"]


def test_unknown_verdict_is_rejected(conn):
    seed(conn)
    response = client.get("/tests", params={"verdict": "banana"})
    assert response.status_code == 422


def test_limit_must_be_at_leat_one(conn):
    response = client.get("/tests", params={"limit": 0})
    assert response.status_code == 422


def test_empty_database_gives_an_empty_list(conn):
    response = client.get("/tests")
    assert response.status_code == 200
    assert response.json() == []  


def test_one_test_includes_its_history(conn):
    seed(conn)
    response = client.get("/tests/tests.test_a::test_flaky")
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "flaky"
    outcomes = [item["outcome"] for item in data["history"]]
    assert outcomes == ["passed", "failed", "passed", "failed", "passed"]


def test_unknown_test_gives_404(conn):
    seed(conn)
    response = client.get("/tests/tests.test_a::does_not_exist")
    assert response.status_code == 404


def test_report_is_plain_text(conn):
    seed(conn)
    response = client.get("/report")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "[FLAKY] tests.test_a::test_flaky" in response.text


def test_report_on_empty_database_says_so(conn):
    response = client.get("/report")
    assert "No test results" in response.text


def test_missing_database_gives_503(tmp_path, monkeypatch):
    monkeypatch.setenv("FLAKERADAR_DB", str(tmp_path / "nope.db"))
    response = client.get("/tests")
    assert response.status_code == 503
    assert "Database file not found" in response.json()["detail"]


def test_api_includes_confidence_fields(conn):
    seed(conn)
    data = client.get("/tests", params={"verdict": "flaky"}).json()[0]
    assert 0.0 <= data["rate_low"] <= data["failure_rate"] <= data["rate_high"] <= 1.0
    assert data["confidence"] in {"low", "medium", "high"}


def test_api_includes_a_patterns_field(conn):
    seed(conn)
    data = client.get("/tests", params={"verdict": "flaky"}).json()[0]
    assert data["patterns"] == []


def test_history_items_include_the_message(conn):
    seed(conn)
    data = client.get("/tests/tests.test_a::test_flaky").json()
    assert "message" in data["history"][0]


def test_overlong_test_id_is_rejected(conn):
    response = client.get("/tests/" + "x" * 501)
    assert response.status_code == 422


def test_test_id_at_the_limit_is_accepted(conn):
    response = client.get("/tests/" + "x" * 500)
    assert response.status_code == 404


def test_too_many_requests_get_429(conn, monkeypatch):
    monkeypatch.setattr(limiter, "limit", 3)
    responses = [client.get("/tests") for _ in range(5)]
    assert [r.status_code for r in responses] == [200, 200, 200, 429, 429]
    assert int(responses[-1].headers["retry-after"]) >= 1


def test_health_is_not_rate_limited(conn, monkeypatch):
    monkeypatch.setattr(limiter, "limit", 1)
    codes = [client.get("/health").status_code for _ in range(3)]
    assert codes == [200, 200, 200]