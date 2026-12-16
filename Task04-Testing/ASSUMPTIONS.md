# Assumptions and decisions

All input orders are fictional. The original dictionary gives field names, examples and units; the following constraints are inherited from the Task 01–03 implementation rather than additional requirements stated by SWYNEX.

| Field | C# type | Validation and unit |
|---|---|---|
| order_id | string? | Required nonblank text, unique case-sensitive key; URL-safe path segment assumed |
| customer_id | string? | Required nonblank text |
| total | decimal? | Required, nonnegative; fictional practice value, no currency specified |
| status | string? | Required, exactly open, pending or closed |
| created_date | DateOnly? | Required, ISO yyyy-MM-dd; no timezone assumed |

Missing values are not imputed. Duplicate creation returns HTTP 409 without overwriting data. Invalid or missing JSON fields return HTTP 400; non-JSON media types return 415. GET of a missing order returns 404. PUT is full replacement and must preserve the route ID. A valid create returns 201 and a Location header. DELETE returns 204. These rules are verified by HTTP response and follow-up reads, not merely by checking response codes. The synthetic test order `SYNTHETIC-T04-001` is created and removed only in a disposable database. The duplicate supplied-order tests use copies of the first fictional record; they do not edit original files.

Task 03 output is preferred; the CSV and mock JSON must match. Fallback reconstructs baseline only if Task 03 output is absent. Existing project code is required for regression. All previous runs are performed afresh, not copied from historical PASS reports. The runner intentionally keeps the existing source unchanged, uses standard-library Python, and produces evidence based on actual results. A failed run may have partial evidence; inspect its summary before submission.
