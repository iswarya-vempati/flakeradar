from app.benchmark import build_synthetic_database
from app.db import connect, init_db
from app.detector import analyze_all


def make_conn():
    conn = connect(":memory:")
    init_db(conn)
    return conn


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_synthetic_database_has_the_requested_size():
    conn = make_conn()
    build_synthetic_database(conn, tests=10, runs=4)
    assert count(conn, "runs") == 4
    assert count(conn, "results") == 40


def test_synthetic_database_can_be_analyzed():
    conn = make_conn()
    build_synthetic_database(conn, tests=10, runs=6)
    assert len(analyze_all(conn)) == 10