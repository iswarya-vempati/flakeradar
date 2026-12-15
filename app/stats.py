from math import sqrt

Z_95 = 1.96
RECENT_WINDOW = 10
TREND_CHANGE = 0.2
HIGH_CONFIDENCE_WIDTH = 0.30
MEDIUM_CONFIDENCE_WIDTH = 0.55


def wilson_interval(failures: int, runs: int, z: float = Z_95) -> tuple[float, float]:
    if runs == 0:
        return (0.0, 1.0)
    p = failures / runs
    denom = 1 + z**2 / runs
    centre = (p + z**2 / (2 * runs)) / denom
    margin = z * sqrt(p * (1 - p) / runs + z**2 / (4 * runs **2)) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def confidence_label(width: float) -> str:
    if width <= HIGH_CONFIDENCE_WIDTH:
        return "high"
    if width <= MEDIUM_CONFIDENCE_WIDTH:
        return "medium"
    return "low"


def trend(failed_flags: list[bool]) -> str:
    if len(failed_flags) < 2 * RECENT_WINDOW:
        return "unknown"
    recent = failed_flags[-RECENT_WINDOW:]
    earlier = failed_flags[:-RECENT_WINDOW]
    change = sum(recent) / len(recent) - sum(earlier) / len(earlier)
    if change >= TREND_CHANGE:
        return "worsening"
    if change <= -TREND_CHANGE:
        return "improving"
    return "steady"