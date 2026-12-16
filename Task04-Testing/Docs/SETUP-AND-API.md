# Order Service — setup and API guide

## Architecture
C# typed model + Data Annotations → ASP.NET Core Minimal API → EF Core DbContext → SQLite Orders table. Task 01 defines the model; Task 02 exposes in-memory CRUD; Task 03 replaces in-memory state with EF Core; Task 04 exercises all three and the final persisted service.

## Reproduce the final test suite
1. Obtain the complete internship repository with all four task folders.
2. Install .NET 10 SDK and Python 3. `dotnet --list-sdks` and `python3 --version` confirm the tools. NuGet restore needs network access on first use.
3. From the repository root: `cd Task04-Testing`, then `bash run-all.sh`.
4. Inspect `Output/test-summary.json` and `Evidence/test-log.txt`. Only a completed PASS summary and matching CSV evidence support success.
5. If a run fails, inspect the named regression log or API server log; rerun after correcting the actual failure. The runner removes old generated Task 04 results before execution. Earlier project directories are not changed.

## Manual API demonstration
After a successful Task 04 run, from `Task03-Persistence` make a separate copy of the exported demonstration database, and point the API at that copy:

```sh
cp Output/orders.db /tmp/swynex-demo-orders.db
ORDER_DB_PATH=/tmp/swynex-demo-orders.db dotnet run --project OrderService.Persistence.csproj -- --urls http://127.0.0.1:5083
```

Use a fresh destination if `/tmp/swynex-demo-orders.db` already exists. Stop with Ctrl+C. The automated tests do not require this manual server.

| Method | Route | Expected success | Error codes |
|---|---|---|---|
| GET | /health | 200 | Database failure |
| GET | /api/orders | 200 | — |
| GET | /api/orders/{id} | 200 | 404 |
| POST | /api/orders | 201 + Location | 400, 409, 415 |
| PUT | /api/orders/{id} | 200 | 400, 404, 415 |
| DELETE | /api/orders/{id} | 204 | 404 |

Example read: `curl -i http://127.0.0.1:5083/api/orders/ORDER-0001`.

Example duplicate (synthetic supplied record; use only the local demo):

```sh
curl -i -X POST http://127.0.0.1:5083/api/orders \
  -H 'Content-Type: application/json' \
  -d '{"order_id":"ORDER-0001","customer_id":"CUSTOMER-001","total":637,"status":"pending","created_date":"2026-01-01"}'
```

Expected: 409 Conflict, no overwrite. A missing customer ID or negative total should instead produce 400. For complete examples see `../Task03-Persistence/requests.http` and the Task 04 HTTP evidence after execution.

## Database setup and migrations
Task 03 uses a pinned local EF Core CLI tool and an InitialCreate migration. Its test runner creates a fresh isolated database, reviews the initial migration SQL for expected table creation and absence of DROP TABLE, applies the migration explicitly, reapplies to verify history, and seeds only an empty table. API startup refuses pending/unapplied migrations. Task 04 reuses that newly migrated database; no new schema is required. See Task 03 README and migration source for the actual schema. Never use these commands against a production database.

## References
- Task 01–03 READMEs and source code in this repository.
- Task 04 supplied practice CSV, dictionary, mock JSON and validation template in `Inputs/`.
