import sys

from app import ingest, report


def write_report(path, body):
    path.write_text(
        '<testsuites><testsuite name="pytest">'
        '<testcase classname="tests.test_a" name="test_x" time="0.01">'
        f"{body}"
        "</testcase></testsuite></testsuites>",
        encoding="utf-8",
    )


def test_ingest_command_loads_reports(tmp_path, monkeypatch, capsys):
    reports = tmp_path / "reports"
    reports.mkdir()
    write_report(reports / "run_1.xml", "")
    db_file = tmp_path / "test.db"
    monkeypatch.setattr(
        sys,
        "argv",
        ["ingest", str(reports), "--commit", "a1", "--db", str(db_file)]
    )
    ingest.main()
    assert "Loaded 1 report(s), skipped 0" in capsys.readouterr().out


def test_report_command_says_when_database_is_missing(
    tmp_path, monkeypatch, capsys
):
    missing = tmp_path / "missing.db"
    monkeypatch.setattr(sys, "argv", ["report", "--db", str(missing)])
    report.main()
    assert "Database file not found" in capsys.readouterr().out