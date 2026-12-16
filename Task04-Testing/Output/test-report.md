# Task 04 — Executed test report

Overall result: **PASS**

- Task 04: 24/24 planned checks passed (24 executed).
- Fresh regression: 50/50 planned checks passed (50 executed).
- See `../Evidence/validation-results.csv` and `../Evidence/regression-results.csv` for detailed expected/observed results.

| Test | Case | Result |
|---|---|---|
| T01 | Normal input: list original orders | PASS |
| T02 | Missing customer ID | PASS |
| T03 | Negative total | PASS |
| T04 | Duplicate supplied order | PASS |
| T05 | Duplicate ID with changed data | PASS |
| T06 | Original order unchanged | PASS |
| T07 | Blank order ID | PASS |
| T08 | Blank customer ID | PASS |
| T09 | Missing total | PASS |
| T10 | Unsupported status | PASS |
| T11 | Invalid calendar date | PASS |
| T12 | Malformed JSON | PASS |
| T13 | Empty request body | PASS |
| T14 | Null JSON body | PASS |
| T15 | Non-numeric total | PASS |
| T16 | Unsupported media type | PASS |
| T17 | Create valid synthetic order | PASS |
| T18 | Duplicate synthetic order | PASS |
| T19 | Invalid update | PASS |
| T20 | Rejected update leaves order intact | PASS |
| T21 | Delete synthetic order | PASS |
| T22 | Deleted order absent | PASS |
| T23 | Final original dataset | PASS |
| T24 | SQLite integrity and data preservation | PASS |
