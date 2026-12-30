from app.db import connect, init_db
from app.repository import HISTORY_QUERY


def test_init_db_creates_tables():
    conn = connect(":memory:")
    init_db(conn)
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    names = {row["name"] for row in rows}
    assert {"runs", "results"} <= names


def test_history_query_uses_the_test_id_index():
    conn = connect(":memory:")
    init_db(conn)
    plan = conn.execute("EXPLAIN QUERY PLAN " + HISTORY_QUERY, ("t::x",)).fetchall()
    details = " ".join(row["detail"] for row in plan)
    assert "idx_results_test_id" in details