Decision Note: Test ID Normalization

1. What problem did we face?
Some test names contain memory addresses or UUIDs that change evry time tests run. Because of this, FlakeRadar may identify the same test as two diffrent tests.

2. What did we decide?
We decided to normalize test names by replacing changing memory addresses with 0x? and UUIDs with <uuid> when generating test IDs. We preserve the original test names in the CaseResult model.

3. Why did we choose this approach?
This approach helps FlakeRadar recognize the same test across multiple runs, even when its memory address or UUID changes.

4. What is the downside?
Two genuinely different tests containing different UUIDs could accidentally get the same normalized ID. This may cause FlakeRadar to treat them as one test.


Basic Flaky Detector - Design Decisions

1. How does FlakeRadar decide whether a test is flaky?
FlakeRadar checks whether a test has both passed and failed under identical conditions (same commit, Python version, and operating system). If the results are inconsistent, it classifies the test as flaky. It requires at least five runs before making a classification. Errors are treated as failures, while skipped tests are ignored.

2. Why are changes across commits weaker evidence?
When a test's result changes across different commits, the code itself may have changed. The result could be due to a bug fix or a newly introduced bug rather than randomness. Therefore, changes across commits are weaker evidence of flakiness.

3. What are the limitations of this detector?
The detector considers only recorded conditions. Changes in libraries, machine load, or execution time may go unnoticed. Missing environment information may also affect how runs are grouped. The minimum requirement of five runs is a judgment-based threshold, not a proven confidence measure. Additionally, analyzing every test may become slower as the database grows.

Decision: Confidence Range and Trend

1. Why did we use a range instead of only failure rate?
Failure rate tells us how many times a test failed compared to the total number of runs. But just knowing the failure rate is not always enough.
For example, a test that failed 1 out of 3 runs and another test that failed 10 out of 30 runs both have a 33% failure rate. But the second test has more runs, so we have more information about it. That is why we use a 95% Wilson confidence interval. It gives a range instead of just one value. When there are more runs, the range usually becomes smaller.

2. Why do we rank tests using the lower value of the range?
We rank tests using rate_low instead of just counting the number of failures. This helps us give priority to tests that have stronger evidence of being unrealiable. For example, a test that failed 4 out of 8 runs can rank higher than a test that failed 6 out of 60 runs, even though the second test has more failures.

3. About the threshold values
We use following values in the project:
HIGH_CONFIDENCE_WIDTH = 0.30
MEDIUM_CONFIDENCE_WIDTH = 0.55
RECENT_WINDOW = 10
These values are selected based on my understanding. They are not fixed scientifically proven values. We can change them later after testing with real-world data.

4. Limitations
The confidence range assumes that every test run is independent. But in real situations, multiple test runs can fail because of the same network or environment problem. So, the actual uncertainity may be greater than the calculated range. Also, high confidence does not always mean that the result is correct. It only means that we have more data to support the result.

Decision: Collecting GitHub CI Rerun History

1. Why did we choose rerun history instead of test report files?
We chose GitHub rerun history because downloading test report files requires authentication, even for public repositories. Also, these files are deleted after a certain period. Instead, we use GitHub's API to check whether a job failed in one attempt and passed in another attempt.

2. Why do we consider attepts to be from the same code?
When GitHub reruns a workflow, it uses the same commit (same version of code). So, if a job fails in the first attempt but passes in the second attempt, it may indicate that the job is unreliable.

3. Why do we collect all atttempts of a run together?
We collect all attempts of a run before saving them to the database. If the GitHub API rate limit is reached in the middle of collecting a run, we discard that runs incomplete data.

4. Limitations
-> out analysis works at the job level, not at the individual test level.
-> A job may fail and pass again because of network problems, GitHub issues or other reasons. So, it is not always a flaky test.
-> We only check runs that were rerun. We cannot calculate the actual failure rate.
-> We can only collect up to 100 jobs for each attempt.
-> GitHub has API request limits, especially when we do not use a token.
-> The results are only hins about unreliable CI jobs, not proof of flaky tests.

Decision: Evidence Patterns

FlakeRadar now checks for two patterns when analyzing flaky tests:
1. Timeout pattern: Checks whether at least 2 failures mention a timeout and whether timeouts make up at least 50% of all failures.
2. Environment pattern: Checks whether failures happen mpre often in a particular Python version or operating system. It compares failure-rate ranges and reports a pattern only when the ranges do not overlap.
We use these checks to provide clues about possible failure patterns, not to prove their causes. If the environment ranges overlap, FlakeRadar does not report a pattern because the difference may not be strong enough. The thresholds(2 timeouts failures, 50% timeout share, and 5 runs per environment) are chosen settings and may need adjustment with real-world data.

Limitations:
-> Error messages may not always clearly identify timeouts.
-> environment information is supplied through command-line labels, so incorrect labels can affect the results.
-> A pattern shows a possible connection, not proof of the actual cause.
-> Test-order failures and external-service problems are not checked.

Decisions: Performance and Security
-> Database index: Added an index on results.test_id to improve history lookup speed.
-> Atomic loading: Used transactions so data is saved completely or rolled back if loading fails.
-> XML security: Used defusedxml to protect against unsafe XML entity attacks.
-> Input validation: Limited test IDs to 500 characters.
-> Rate limiting: Added a sliding-window rate limiter to control excessive API requests.

Limitations: Benchmarks use synthetic data, the rate limiter is stored in memory, and authentication is not included.