import sqlite3
from typing import Optional

from app.models import CaseResult
from app.github_source import AttemptRecord


def add_run(
    conn: sqlite3.Connection,
    commit_sha: str,
    python_version: Optional[str] = None,
    os_name: Optional[str] = None,
    attempt: int = 1,
    report_hash: Optional[str] = None,
    commit: bool = True
) -> int:
    cursor = conn.execute(
        "INSERT INTO runs (commit_sha, python_version, os, attempt, report_hash) "
        "VALUES (?, ?, ?, ?, ?)",
        (commit_sha, python_version, os_name, attempt, report_hash),  
    )
    if commit:
        conn.commit()
    return cursor.lastrowid


def add_results(
    conn: sqlite3.Connection, 
    run_id: int, 
    results: list[CaseResult],
    commit: bool = True,
) -> None:
    rows = [
        (
            run_id,
            r.test_id,
            r.classname,
            r.name,
            r.outcome,
            r.duration,
            r.message,
        )
        for r in results
    ]
    conn.executemany(
        "INSERT INTO results "
        "(run_id, test_id, classname, name, outcome, duration, message) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    if commit:
        conn.commit()


HISTORY_QUERY = """
    SELECT results.outcome, results.duration, results.message,
           runs.commit_sha, runs.python_version, runs.os, runs.created_at
    FROM results
    JOIN runs ON runs.id = results.run_id
    WHERE results.test_id = ?
    ORDER BY runs.id
"""


def get_history(conn: sqlite3.Connection, test_id: str) -> list[sqlite3.Row]:
    return conn.execute(HISTORY_QUERY, (test_id,)).fetchall()


def run_exists(conn: sqlite3.Connection, report_hash: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM runs WHERE report_hash = ?", (report_hash,)
    ).fetchone()
    return row is not None


def list_test_ids(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT DISTINCT test_id FROM results ORDER BY test_id"
    ).fetchall()
    return [row["test_id"] for row in rows]


def add_ci_attempts(conn: sqlite3.Connection, records: list[AttemptRecord]) -> int:
    before = conn.total_changes
    conn.executemany(
        "INSERT OR IGNORE INTO ci_attempts "
        "(repo, run_id, attempt, workflow_name, head_sha, job_name, "
        "conclusion, started_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                r.repo,
                r.run_id,
                r.attempt,
                r.workflow_name,
                r.head_sha,
                r.job_name,
                r.conclusion,
                r.started_at,
            )
            for r in records
        ],
    )
    conn.commit()
    return conn.total_changes - before


def list_ci_attempts(conn: sqlite3.Connection, repo: str) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM ci_attempts WHERE repo = ? ORDER BY run_id, attempt, job_name",
        (repo,),
    ).fetchall()