import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    commit_sha TEXT NOT NULL,
    python_version TEXT,
    os TEXT,
    attempt INTEGER NOT NULL DEFAULT 1,
    report_hash TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    test_id TEXT NOT NULL,
    classname TEXT NOT NULL,
    name TEXT NOT NULL,
    outcome TEXT NOT NULL,
    duration REAL NOT NULL,
    message TEXT
);

CREATE INDEX IF NOT EXISTS idx_results_test_id ON results (test_id);

CREATE TABLE IF NOT EXISTS ci_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repo TEXT NOT NULL,
    run_id INTEGER NOT NULL,
    attempt INTEGER NOT NULL,
    workflow_name TEXT NOT NULL,
    head_sha TEXT NOT NULL,
    job_name TEXT NOT NULL,
    conclusion TEXT NOT NULL,
    started_at TEXT NOT NULL,
    UNIQUE (repo, run_id, attempt, job_name)
);
"""


def connect (path: str = "flakeradar.db") -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()