# SWYNEX .NET Development Internship — Task 02
## Build ASP.NET API | Simulated Order Service

### Objective
Extend the typed model from Task 01 into a local ASP.NET Core REST API. Implement HTTP endpoints with meaningful status codes, preserve the five supplied fields, and record actual validation evidence. All records are fictional practice data.

### Setup and execution
Requirements: .NET 10 SDK and Python 3 (standard library only). No external NuGet packages, databases, API keys or real accounts are used.

From this folder, run:

```sh
bash run-all.sh
```

Or on any platform: `python3 run-all.py` (use `python` if that is the local Python 3 executable). This copies the input, checks the baseline, builds the API, starts it on a free loopback port, waits for readiness, performs 17 actual HTTP tests, saves request/response evidence and output, then shuts down only the API process it started. It exits nonzero if build or validation fails. Do not claim a test passed until it has been executed.

To manually explore the API after running the tests:

```sh
dotnet run --project OrderService.Api.csproj -- --urls http://127.0.0.1:5082
```

Open `http://127.0.0.1:5082/` for the endpoint directory, or `/api/orders` for the seed orders. Stop the server with Ctrl+C. A sample HTTP request file is supplied; curl also works.

### Endpoints
| Method | Path | Success | Other responses |
|---|---|---|---|
| GET | `/api/orders` | 200 list | — |
| GET | `/api/orders/{id}` | 200 object | 404 missing |
| POST | `/api/orders` | 201 object + Location | 400 invalid, 409 duplicate, 415 wrong content type |
| PUT | `/api/orders/{id}` | 200 updated object | 400 invalid or ID mismatch, 404 missing, 415 wrong content type |
| DELETE | `/api/orders/{id}` | 204 no body | 404 missing |
| GET | `/health` | 200 ready | — |

### Original-to-output workflow
1. `Inputs/` preserves the supplied CSV, dictionary, JSON and validation template; `Working/practice-data-working.csv` is a separate copy.
2. Prefer `../Task01-OrderService/Output/validated-orders.json` as the seed; compare it against the Task 02 CSV and mock JSON. If unavailable, reconstruct the equivalent seed from CSV. Stop on mismatch. Record the chosen source in `Working/baseline-source.txt`.
3. `Models/Order.cs` is reused from Task 01. `Program.cs` validates the seed and exposes ASP.NET Core Minimal API endpoints using an in-memory concurrent dictionary. Validate request models with Data Annotations and return errors without silently substituting missing values.
4. `run-all.py` drives actual HTTP requests and checks status plus response content, including the Location header and restoration of the original 24 records.
5. `Output/initial-orders.json` and `Output/final-orders.json` are API responses from the test run; both should match the supplied dataset. The synthetic create/update/delete case is isolated and removed during testing.

### Validation and evidence
The first three cases follow the supplied template: normal input (200 with 24 matching records), missing required customer ID (400), and negative total (400). Additional tests cover retrieval, missing IDs, empty JSON, invalid status/date, create, duplicate, update, route mismatch, delete, unsupported media type, and final dataset integrity (17 total).

After execution, inspect `Evidence/validation-results.csv` (expected vs observed and pass/fail), `Evidence/http-evidence.json` (actual request/response bodies), `Evidence/api-test-log.txt`, `Evidence/build-log.txt` and `Evidence/api-server-log.txt`. `Evidence/input-preflight.txt` is an independent data-only check and does not prove HTTP execution. Initial package contains no fabricated HTTP results.

### Assumptions and limitations
See `ASSUMPTIONS.md`. Task 02 is a local simulation, not a production deployment. All changes are in memory; restart resets the baseline. Persistence belongs to Task 03. No authentication, authorization, pagination, production error handling or deployment is implemented. Python test runner is tailored to the supplied 24-record fixture and its integral totals. No Swagger UI is required; endpoints are documented here and in `requests.http`.

### Verified execution results
- 17/17 automated HTTP tests passed.
- 24/24 original order records preserved.
- CRUD operations successfully validated.
- HTTP status codes verified.
- Initial and final datasets match.
- Actual HTTP evidence is available in Evidence/.
