from typing import Optional

from pydantic import BaseModel


class PatternOut(BaseModel):
    pattern: str
    summary: str
    evidence: str


class FindingOut(BaseModel):
    test_id: str
    runs: int
    failures: int
    transitions: int
    inconsistent_groups: int
    verdict: str
    evidence: str
    failure_rate: float
    rate_low: float
    rate_high: float
    confidence: str
    trend: str
    patterns: list[PatternOut] = []


class HistoryItem(BaseModel):
    outcome: str
    duration: float
    commit_sha: str
    python_version: Optional[str] = None
    os: Optional[str] = None
    message: Optional[str] = None
    created_at: str


class FindingDetail(FindingOut):
    history: list[HistoryItem]