# Input assumptions and decisions

Recorded before processing the working copy. All inputs are fictional practice data supplied with SWYNEX Task 01, except explicitly labeled synthetic negative tests.

| Field | C# type | Rule / unit |
|---|---|---|
| order_id | string? | Required, nonblank text. Preserve original identifier. |
| customer_id | string? | Required, nonblank text. Preserve original identifier. |
| total | decimal? | Required, nonnegative decimal; fictional practice value, currency not specified. Zero is allowed. |
| status | string? | Required; exactly open, pending or closed, based on observed supplied values; case-sensitive. |
| created_date | DateOnly? | Required; date-only ISO yyyy-MM-dd in supplied files. No time zone is assumed. |

Nullable input-facing properties deliberately distinguish missing values from zero or a default date. Validation attributes enforce required fields, nonnegative totals and the allowed statuses. Parsing validates numeric and date formats before attributes are evaluated. No missing value is replaced, no source IDs are reformatted, and no currency is inferred. No identifier pattern, uniqueness rule, upper business limit or future-date restriction is imposed because the dictionary does not specify them. The status set, nonnegative total and date-only scope are explicit project assumptions, not additional rules stated by SWYNEX. DateOnly cannot represent timestamps; a future timestamp input would require revisiting this decision. CSV input is authoritative; supplied JSON is a cross-check. No API, database, credentials or real personal data are used.
