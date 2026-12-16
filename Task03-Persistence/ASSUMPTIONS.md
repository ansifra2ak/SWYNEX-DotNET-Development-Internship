# Input assumptions and persistence decisions

All records are synthetic. The Task 02 API semantics and Task 01 model validation are preserved.

| Field | C# type | SQLite representation | Rule |
|---|---|---|---|
| order_id | string? | TEXT | Required, nonblank, unique case-sensitive primary key |
| customer_id | string? | TEXT | Required, nonblank |
| total | decimal? | TEXT | Required, nonnegative; no currency supplied; zero allowed |
| status | string? | TEXT | Required, open/pending/closed only, case-sensitive |
| created_date | DateOnly? | TEXT | Required, ISO yyyy-MM-dd, no timezone |

Nullable input properties distinguish missing data from defaults; EF maps validated values to required database columns. No silent replacement or rounding. Database checks supplement API validation; SQLite type affinity and CAST do not fully validate arbitrary direct SQL numeric/date formats. IDs should be URL-safe path segments. PUT replaces the order and requires matching ID; duplicate POST returns 409. SQLite is chosen to avoid separate server installation. The initial migration is generated via pinned EF CLI and applied explicitly to a new test DB; the API itself never calls EnsureCreated or Migrate, and startup does not reseed. Test mutations use SYNTHETIC-T03-001 and are cleaned up before exporting the verified DB. Reruns use isolated temporary databases and overwrite the output artifact only after success. Original supplied inputs and Task 02 source files are never changed. No passwords, real records or external systems are used.
