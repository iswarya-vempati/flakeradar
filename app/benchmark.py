import argparse
import platform
import random
import sqlite3
import time
from pathlib import Path

from app.db import connect, init_db
from app.detector import analyze_all
from app.repository import get_history, list_test_ids


def build_synthetic_database(conn, tests: int, runs: int, seed: int = 1) -> None:
    rng = random.Random(seed)
    for run_number in range(runs):
        conn.execute(
            "INSERT INTO runs (commit_sha, python_version, os, attempt) "
            "VALUES (?, ?, ?, ?)",
            (f"syntehtic{run_number // 5}", "3.9", "Linux", 1),
        )
    rows = []
    for test_number in range(tests):
        failure_chance = 0.2 if test_number % 20 == 0 else 0.0
        for run_id in range(1, runs + 1):
            outcome = "failed" if rng.random() < failure_chance else "passed"
            rows.append(
                (
                    run_id,
                    f"synthetic.module::test_{test_number}",
                    "synthetic.module",
                    f"test_{test_number}",
                    outcome,
                    0.01,
                    None,
                )
            )
    conn.executemany(
        "INSERT INTO results "
        "(run_id, test_id, classname, name, outcome, duration, message) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()


def timed(function):
    start = time.perf_counter()
    result = function()
    return result, time.perf_counter() - start


def main() -> None:
    cli = argparse.ArgumentParser(
        description="Mesaure FlakeRadar speed on synthetic data"
    )
    cli.add_argument("--tests", type=int, default=1000, help="number of tests")
    cli.add_argument("--runs", type=int, default=50, help="runs per test")
    cli.add_argument(
        "--db", default="scratch/benchmark.db", help="database file(replaced)"
    )
    cli.add_argument(
        "--no-index", action="store_true", help="drop the test_id index first"
    )
    args = cli.parse_args()

    path = Path(args.db)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()

    conn = connect(str(path))
    init_db(conn)
    if args.no_index:
        conn.execute("DROP INDEX IF EXISTS idx_results_test_id")
        conn.commit()
    has_index = (
        conn.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type = 'index' AND name = 'idx_results_test_id'"
        ).fetchone()
        is not None
    )

    _, build_seconds = timed(
        lambda: build_synthetic_database(conn, args.tests, args.runs)
    )
    test_ids = list_test_ids(conn)
    sample = test_ids[len(test_ids) // 2]
    _, history_seconds = timed(lambda: [get_history(conn, sample) for _ in range(20)])
    _, analyze_seconds = timed(lambda: analyze_all(conn))
    conn.close()

    print("SYNTHETIC DATA: made up by this tool, not real test results")
    print(
        f"Python {platform.python_version()}, SQLite {sqlite3.sqlite_version}, "
        f"{platform.system()}"
    )
    print(
        f"Tests: {args.tests}, runs per test: {args.runs}, "
        f"result rows: {args.tests * args.runs}"
    )
    print(f"Index on results.test_id: {'yes' if has_index else 'no'}")
    print(f"Building the data: {build_seconds:.2f} s")
    print(f"One history lookup (average of 20): {history_seconds / 20 * 1000:.2f} ms")
    print(f"analyze_all over every test: {analyze_seconds:.2f} s")


if __name__ == "__main__":
    main()