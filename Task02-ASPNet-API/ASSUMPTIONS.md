# Input assumptions and API decisions

All data is synthetic. Field definitions and validation are inherited from Task 01.

| Field | C# type | Rule |
|---|---|---|
| order_id | string? | Required, preserve text; unique, case-sensitive ID in the API |
| customer_id | string? | Required, preserve text |
| total | decimal? | Required, nonnegative; no currency specified |
| status | string? | Required; open, pending or closed (case-sensitive) |
| created_date | DateOnly? | Required, ISO yyyy-MM-dd; no timezone |

Missing values are not imputed. Use JSON objects for POST and PUT; PUT is full replacement and IDs must match the route. IDs should be URL-safe single path segments for this demonstration. Duplicate creation is rejected, not overwritten. Zero totals are allowed. The fixture has 24 unique order IDs; uniqueness is an explicit API assumption, not a dictionary requirement. A successful POST returns 201 with Location; DELETE returns 204. Invalid JSON or model constraints produce 400; non-JSON content produces 415. Nonexistent orders produce 404. The synthetic test order uses ID SYNTHETIC-T02-001, separate from the supplied input. No currency, time zone or additional business restrictions are inferred. Data is stored only in memory; no real systems or personal data are involved.
