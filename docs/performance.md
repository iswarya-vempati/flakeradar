# Performance notes

All numbers below are from synthetic data made by app/benchmark.py, measured on my laptop (Python X, SQLite Y, Windows). They show relative changes, not what real projects would see.

|        Setting       | Index | One history lookup |analyze_all |
|----------------------|-------|--------------------|------------|
| 1000 tests x 50 runs | no    | ... ms             | ... s      |
| 1000 tests x 50 runs | yes   | ... ms             | ... s      |

What I changes: added an index on results.test_id.
What it cost: loading the data took ... s longer.
What I did not change, and why: one query per test in analyze_all.