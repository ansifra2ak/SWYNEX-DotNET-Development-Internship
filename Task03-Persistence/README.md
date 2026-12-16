# SWYNEX .NET Development Internship — Task 03
## Add persistence | Simulated Order Service

### Objective
Extend the Task 02 REST API with an EF Core database layer, SQLite storage and controlled migrations. All data is fictional and local. The five original field names and validation rules are retained.

### Requirements and execution
- .NET 10 SDK, Python 3 (standard library, including sqlite3), internet access for first NuGet/tool restore.
- EF Core SQLite provider and design tools pinned to 10.0.10. No global tool installation or external database server is required.

From the Task03-Persistence folder:

```sh
bash run-all.sh
```

The runner validates the supplied CSV and JSON against Task 02 final output (if available), restores dependencies, scaffolds `InitialCreate` only if absent, generates a reviewable migration SQL script, checks for an Orders table creation and absence of DROP TABLE, applies the named migration to a new isolated SQLite test database, reapplies it to verify migration history, builds, seeds 24 orders using EF Core, runs 23 automated checks across four API starts, and exports the database and JSON after verification. The migration and model snapshot generated in `Migrations/` must be committed with the results. No existing database is used for the migration test. A successful run exports/replaces the demonstration artifact `Output/orders.db`; keep any manual edits elsewhere. The test runner does not claim success until the checks execute. Nonzero exit means failure.

### Architecture
- `Models/Order.cs`: unchanged Task 01/02 typed model and data annotations.
- `Data/OrderDbContext.cs`: EF Core mapping and design-time context factory; `Orders` table with unique order ID primary key, required fields and checks for nonblank IDs, nonnegative total and allowed statuses.
- `Program.cs`: scoped DbContext and persisted CRUD through EF Core. The API does not migrate or seed automatically on startup. Explicit `--seed` requires an empty table and inserts only the validated baseline.
- `Migrations/`: initial migration and snapshot, generated on the first actual local run. `Evidence/initial-migration.sql` is the generated SQL; `Evidence/migration-log.txt` records migration commands and results. Never apply this to real data.
- `Output/orders.db`: SQLite artifact from a completed successful run. `initial-orders.json` and `final-orders.json` are actual API responses, not fabricated samples.

### Original-to-output workflow
1. Preserve `Inputs/` files unchanged; save byte-for-byte CSV working copy in `Working/`.
2. Compare CSV and mock JSON with `../Task02-ASPNet-API/Output/final-orders.json`. If unavailable, reconstruct from CSV and document fallback in `Working/baseline-source.txt`. Stop if any mismatch.
3. Explicitly scaffold, generate SQL, and apply `InitialCreate` to an isolated local database, then seed using EF Core. Repeated migration application must not duplicate the migration.
4. Run actual HTTP requests and SQLite queries. Stop and restart the API between create, update and delete phases; no automatic seed is executed on restart.
5. Compare final API output and database records with all 24 baseline orders; export a consistent SQLite backup only after all checks pass.

### Endpoints
| Method | Route | Success | Other responses |
|---|---|---|---|
| GET | /api/orders | 200 | — |
| GET | /api/orders/{id} | 200 | 404 |
| POST | /api/orders | 201 + Location | 400, 409, 415 |
| PUT | /api/orders/{id} | 200 | 400, 404, 415 |
| DELETE | /api/orders/{id} | 204 | 404 |
| GET | /health | 200 | Database errors fail the request |

### Validation plan
| ID | Test | Expected |
|---|---|---|
| T01 | List seeded orders | 200, 24 matching records |
| T02 | Missing customer ID | 400 |
| T03 | Negative total | 400 |
| T04 | Read existing order | 200 |
| T05 | Unknown order | 404 |
| T06 | Empty JSON | 400 |
| T07 | Invalid status | 400 |
| T08 | Invalid date | 400 |
| T09 | Create synthetic order | 201, Location header |
| T10 | Duplicate ID | 409 |
| T11 | Inspect SQLite after process stops | 25 rows, new order present |
| T12 | Read after restart | 200, created order survives |
| T13 | Update order | 200 |
| T14 | Route/body ID mismatch | 400 |
| T15 | Update survives restart | 200, changed values |
| T16 | Delete synthetic order | 204 |
| T17 | Deletion survives restart | 404 |
| T18 | Final API data | 200, 24 matching records |
| T19 | Wrong content type | 415 |
| T20 | Migration history | Exactly one InitialCreate entry |
| T21 | Direct SQLite invalid status | Check constraint rejects row |
| T22 | SQLite integrity | PRAGMA integrity_check = ok |
| T23 | Final SQLite rows | 24 matching original records |

### Evidence
`Evidence/validation-results.csv` follows the supplied template, with expected, observed, pass/fail and evidence references. `http-evidence.json` contains HTTP request/response results; `database-evidence.json` contains SQLite checks; `database-test-log.txt` records test summary and API process IDs. Migration SQL, migration log, seed log, build log, server log and database schema provide additional evidence. `input-preflight.txt` is an independent data check only, not evidence of EF Core execution.

### Manual demonstration after successful execution
Run from this folder (uses exported database by default):

```sh
dotnet run --project OrderService.Persistence.csproj -- --urls http://127.0.0.1:5083
```

Open http://127.0.0.1:5083/api/orders or http://127.0.0.1:5083/health. Ctrl+C stops server. Manual writes change the exported database; use a copy via ORDER_DB_PATH for experimentation. To apply a reviewed migration to a separate sandbox DB, set ORDER_DB_PATH to that file and use `dotnet ef database update InitialCreate --project OrderService.Persistence.csproj`. Do not seed a nonempty database.

### Assumptions and limitations
See `ASSUMPTIONS.md`. Local loopback demonstration only, with no authentication, deployment, concurrency stress testing, production migration approval or general-purpose import workflow. The fixed 24-record fixture and integral numeric comparison are test constraints, not universal business rules. SQLite decimal is stored as TEXT to retain precision; numeric cast in a database check is a supplementary nonnegative guard, not a complete decimal-format validator. API validation enforces decimal parsing, ISO date and nonblank input. Direct arbitrary SQL writes are outside the supported interface.

### Status
Successfully compiled and executed. All 23 automated validation tests passed. EF Core migration applied and SQLite persistence verified.

### References
- https://learn.microsoft.com/en-us/ef/core/get-started/netcore/new-db-sqlite
- https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/applying
- https://learn.microsoft.com/en-us/ef/core/cli/dotnet

### Verified execution results
- 23/23 automated validation tests passed.
- 24/24 original orders preserved.
- EF Core migration applied successfully.
- Create, update and delete persistence verified across API restarts.
- SQLite database integrity check passed.
- Initial and final datasets match.
- Database and execution evidence included.
