# SWYNEX .NET Development Internship — Task 04
## Test and document | Simulated Order Service

### Objective
Test invalid and duplicate orders against the persisted ASP.NET Core API, verify that rejected requests do not modify the database, and document reproducible setup. All inputs are fictional. This task adds tests and documentation, not a new API.

### Setup
Keep this folder beside `Task01-OrderService`, `Task02-ASPNet-API` and `Task03-Persistence` in the same repository. Install the .NET 10 SDK and Python 3 (with sqlite3 in its standard library). Internet access may be needed for the initial NuGet and local EF tool restore; no separate database server, keys or real accounts are needed. The EF Core versions are inherited from Task 03 (10.0.10).

From the repository root:

```sh
cd Task04-Testing
bash run-all.sh
```

On Windows, run `python run-all.py` from this folder (the runner uses `python3` to launch earlier Python scripts; install a compatible alias or use a shell with python3 available). The intended verified environment is macOS ARM64. The script exits nonzero on failures. Read `Evidence/test-log.txt` and `Output/test-summary.json`; do not report unexecuted cases as passing.

### Workflow
1. Preserve the four supplied input files unchanged. Save a byte-for-byte CSV copy in `Working/`.
2. Check 24 unique order IDs and compare CSV with the supplied mock JSON and Task 03 final output. If that output file is unavailable, reconstruct the baseline from the CSV and record the source. Previous task source folders are still required.
3. Copy all three earlier projects into an isolated temporary workspace, excluding build artifacts and old evidence/output. Execute Task 01 (10 model checks), Task 02 (17 HTTP checks), Task 03 (23 persistence checks), and compare each newly generated output with the Task 04 baseline. The original project folders are not modified.
4. Launch the freshly built Task 03 API against its disposable SQLite database on a free loopback port. Submit real HTTP requests for valid, missing, invalid and duplicate orders. Compare response codes, bodies and Location headers as applicable. Explicitly confirm duplicate requests and invalid updates cannot overwrite existing data.
5. Remove the synthetic test order, compare the final API response and SQLite rows with the original 24 orders, inspect migration history and run `PRAGMA integrity_check`. Export the verified database only when all 24 targeted checks pass. Stop the API and delete temporary projects.
6. Generate separate Task 04 and regression CSVs, HTTP evidence, database evidence, logs, JSON output and a Markdown report. No result is prefilled as PASS.

### Test coverage
| Group | Planned checks |
|---|---:|
| Fresh Task 01 model regression | 10 |
| Fresh Task 02 API regression | 17 |
| Fresh Task 03 database regression | 23 |
| Task 04 targeted checks | 24 |
| Total executed checks if complete | 74 |

Counts include repeated regression cases; these are not 74 distinct requirements. See [test plan](Docs/TEST-PLAN.md), [setup and API guide](Docs/SETUP-AND-API.md), and [assumptions](ASSUMPTIONS.md).

### Evidence and output
- `Evidence/validation-results.csv`: Task 04 cases, matching the supplied template columns.
- `Evidence/regression-results.csv`: fresh results from the three earlier projects, prefixed by task.
- `Evidence/*-regression-log.txt`: captured stdout/stderr from each rerun, with local workspace paths redacted.
- `Evidence/http-evidence.json`: actual request/response pairs and verdicts.
- `Evidence/database-evidence.json`: SQLite row count, comparison, integrity and migration history.
- `Evidence/test-log.txt`, `api-server-log.txt`: execution summary and server log.
- `Output/test-summary.json`, `test-report.md`: generated results; `initial-orders.json`, `final-orders.json`: actual API output; `verified-orders.db`: exported database after targeted success.
- `Evidence/input-preflight.txt`: independent input-only verification, not proof of C# or HTTP execution.

### Limitations
This is a local synthetic fixture, not production software. No authentication, authorization, load testing, deployment, production migration approval, or comprehensive concurrency coverage. The tests verify the observed behavior of the supplied API and the documented constraints, not all possible inputs. SQLite totals are stored as TEXT; comparisons in this runner are limited to the supplied integral totals and synthetic integral tests. IDs are assumed URL-safe and case-sensitive. The temporary database is not a real customer database. The runner requires the prior source folders; it does not reconstruct a missing API implementation.

### Execution status
Successfully executed all 74 planned checks. All tests passed.

### Verified execution results

- Task 01 regression: 10/10 passed.
- Task 02 regression: 17/17 passed.
- Task 03 regression: 23/23 passed.
- Task 04 targeted tests: 24/24 passed.
- Overall: 74/74 automated checks passed.
- Invalid and duplicate orders correctly rejected.
- All 24 original records preserved.
- SQLite database integrity verified.
- Complete execution evidence and documentation included.
