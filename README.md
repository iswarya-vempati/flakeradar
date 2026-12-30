# flakeradar
![tests](https://github.com/iswarya-vempati/flakeradar/actions/workflows/tests.yml/badge.svg)
when we perform a test on a code sometimes it passes and sometimes it fails so our flakeradar will maintain a record of these test results

FlakeRadar

One line: FlakeRadar is a tool that reads the test results from a project’s CI robot and tells the team which tests are unreliable, and why.

The problem
Some tests pass and fail at random even when the code hasn’t changed. These are called flaky tests. Programmers waste hours investigating false alarms or re-running the robot until it turns green. Worse, people start ignoring failures, so a real bug can hide behind “probably flaky.” Large companies like Atlassian have built internal tools for this, but small teams and open-source projects rarely have one.

Who needs it

Developers who are tired of red results they can’t trust.
Maintainers of open-source projects whose CI keeps failing randomly.
Small teams that can’t afford a paid tool.

What FlakeRadar will do (the MVP, first working version)

Fetch test results from a public project’s GitHub Actions history.
Store every result in a database, with the test name, pass or fail, the code version, and the time.
Find flaky tests using simple, explainable rules. The strongest signal is the same test passing and failing on the same code version, because the code didn’t change but the result did. A second signal is how often a test flips between pass and fail over time.
Show a ranked list: “These are the 10 most unreliable tests, and here is the evidence for each.”

What we may add later (only if each solves a real problem)

Group similar failure messages, to guess the likely cause.
Post a comment on a pull request saying “this failure looks like a known flaky test.”
A small dashboard.
Move the database to PostgreSQL and make it faster with indexes.

What it will NOT do

It won’t fix the flaky tests. It only finds them and shows the evidence.
It won’t claim certainty. Detection is based on statistics, so it gives a likelihood, not a guarantee.
It won’t use AI unless AI clearly earns its place.
It won’t use made-up data. We test on real open-source projects.

How it works, in a picture

GitHub Actions (CI results)
          |
          v
  Fetch the results
          |
          v
  Store in the database
          |
          v
  Analyze: which tests flip results?
          |
          v
  Ranked list of flaky tests + evidence

Tools: Python, FastAPI, SQLite (PostgreSQL later), pytest, Git and GitHub, GitHub Actions, VS Code.

How we’ll judge success (honestly)

It finds flaky tests in real open-source projects, and we can show the evidence.
We measure how many of its flags are wrong (false alarms) and say so openly.
You can explain every design decision and its trade-offs.

What you’ll learn by building it: working with a database, building an API, handling messy real data, basic statistics, testing, and deploying a project, all of which appear in placement interviews.


## How to use

1. Put yout JUnit XML reports in a folder.
2. Load them into the database:
   python -m app.ingest path/to/reports --commit abc123
3. See which tests looks flaky:
   python -m app.report


## API
FlakeRadar provides a REST API using FasrAPI. it allows other programs and browsers to access test results, check flaky tests, and view reports.
Each finding also provides some additional information:
-> failure_rate: percentage of test runs that failed
-> rate_low: Lower value of the confidence range
-> rate_high: Upper value of the confidence range
-> confidence: Shows whether the available data has low, medium or high confidence.
-> trend: Shoes whether the test is improving, worsening, steady or unknown.
These details help us understand test failures better and identify which tests need more attention.

### Start the API server
Point the API to your database using FLAKERADAR_DB, then run: 
```bash
uvicorn app.main:app --reload
```

### Available Endpoints
GET /health - Checks whether the API is running, Returns {"status": "ok"}
GET /tests - Returns all tests with their verdicts, showing flaky tests first. Supports verdict and limit filters.
GET /tests/{test_id} - Returns the verdict, evidence, and execution history of a specific test.
GET /report - Returns the test results as a plain-text report.

### Interactive API Documentation
Open `http://127.0.0.1:8000/docs` in your browser to explore and test all available API endpoints.

### Important Note
FlakeRadar's flaky verdicts are indicators of inconsistent test behaviour, not absolute proof that a test is flaky. The results should be reviewed along with their execution history and evidence.

### GitHub CI History
FlakeRadar can collect CI re-run hsitory from public GitHub repositories. It checks jobs that failed in one attempt and passed in another attempt on the same commit.
Usage: python -m app.github_ci owner/name --max-pages 1
Example: python -m app.github_ci pytest-dev/pytest --max-pages 1
An optional FLAKERADAR_GITHUB_TOKEN environment variable can be used to increase the GitHub API request limit.
Note: The results are job-level hints about unreliable CI behaviour. They do not identify individual flaky tests or prove that a job is flaky.

### Evidence Patterns
Timeout pattern: Detects when failure messages frequently mention timeouts.
Environment pattern: Detects when failures are concentrated in a particular Python version or operating system.
These patterns include supporting evidence and are clues, not proven causes. FlakeRadar reports them only when the available evidence is strong enough.

### Performance and Security
FlakeRadar uses a database index for faster history lookups and transactions for safe data loading. It also uses defusedxml for XML protection, validates test ID length,a nd limits API requests. The rate limit can be configured using FLAKERADAR_RATE_LIMIT (default: 60 requests per minute). When the limit is exceeded, the API returns "429 Too Many Requests with a Retry-After" header.