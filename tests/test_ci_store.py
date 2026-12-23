from app.db import connect, init_db
from app.github_source import AttemptRecord
from app.repository import add_ci_attempts, list_ci_attempts


def make_conn():
    conn = connect(":memory:")
    init_db(conn)
    return conn


def record(attempt, conclusion, run_id=1, job="test"):
    return AttemptRecord(
        "o/r", run_id, attempt, "tests", "abc", job, conclusion, "2026-11-01T10:00:00Z"
    )


def test_attempts_are_saved_and_read_back():
    conn = make_conn()
    saved = add_ci_attempts(conn, [record(1, "failure"), record(2, "success")])
    rows = list_ci_attempts(conn, "o/r")
    assert saved == 2
    assert [(r["attempt"], r["conclusion"]) for r in rows] == [
        (1, "failure"),
        (2, "success"),
    ]


def test_saving_the_same_attempts_twice_adds_nothing():
    conn = make_conn()
    add_ci_attempts(conn, [record(1, "failure")])
    assert add_ci_attempts(conn, [record(1, "failure")]) == 0
    assert len(list_ci_attempts(conn, "o/r")) == 1