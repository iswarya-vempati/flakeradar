from collections import Counter
from dataclasses import dataclass
from typing import Optional

from app.stats import wilson_interval

FAIL_OUTCOMES = {"failed", "error"}
TIMEOUT_WORDS = ("timeout", "timed out", "time out", "deadline exceeded")
MIN_TIMEOUT_FAILURES = 2
TIMEOUT_SHARE = 0.5
MIN_RUNS_PER_ENVIRONMENT = 5


@dataclass
class PatternFinding:
    pattern: str
    summary: str
    evidence: str


def value(row, key):
    try:
        return row[key]
    except (KeyError, IndexError):
        return None


def mentions_timeout(message) -> bool:
    text = (message or "").lower()
    return any(word in text for word in TIMEOUT_WORDS)


def find_timeout_pattern(rows) -> Optional[PatternFinding]:
    failures = [row for row in rows if value(row, "outcome") in FAIL_OUTCOMES]
    timeouts = [row for row in failures if mentions_timeout(value(row, "message"))]
    if len(timeouts) < MIN_TIMEOUT_FAILURES:
        return None
    if len(timeouts) / len(failures) < TIMEOUT_SHARE:
        return None
    return PatternFinding(
        pattern="timeout",
        summary="Failures mention a timeout",
        evidence=(
            f"{len(timeouts)} of {len(failures)} failures have a message "
            "mentioning a timeout. This shows what the error text says, "
            "not why it happened."
        ),
    )


def find_environment_patterns(rows) -> list[PatternFinding]:
    findings = []
    fields = (("python_version", "Python version"), ("os", "operating system"))
    for field_name, label in fields:
        runs = Counter()
        fails = Counter()
        for row in rows():
            environment = value(row, field_name)
            outcome = value(row, "outcome")
            if environment is None or outcome == "skipped":
                continue
            runs[environment] += 1
            if outcome in FAIL_OUTCOMES:
                fails[environment] += 1
        usable = sorted(env for env in runs if runs[env] >= MIN_RUNS_PER_ENVIRONMENT)
        if len(usable) < 2:
            continue
        ranges = {env: wilson_interval(fails[env], runs[env]) for env in usable}
        worst = max(usable, key=lambda env: ranges[env][0])
        others = [env for env in usable if env != worst]
        if not all(ranges[worst][0] > ranges[env][1] for env in others):
            continue
        details = "; ".join(
            f"{env}: {fails[env]} of {runs[env]} runs failed "
            f"({ranges[env][0]:.0%} to {ranges[env][1]:.0%})"
            for env in usable
        )
        findings.append(
            PatternFinding(
                pattern="environment",
                summary=f"Failures concentrate in one {label}: {worst}",
                evidence=(
                    f"{details}. Other things may differ between these runs, "
                    "so this is a clue, not a cause."
                ),
            )
        )
    return findings


def analyze_patterns(rows) -> list[PatternFinding]:
    findings = []
    timeout = find_timeout_pattern(rows)
    if timeout is not None:
        findings.append(timeout)
    findings.extend(find_environment_patterns(rows))
    return findings