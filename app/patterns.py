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