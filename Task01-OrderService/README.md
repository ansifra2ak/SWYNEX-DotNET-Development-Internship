# SWYNEX .NET Development Internship — Task 01
## Define C# models | Simulated Order Service

### Objective
Define a typed C# order model and validation attributes for the five supplied fields. The assignment uses synthetic practice data only. No API or persistence is included; those belong to later tasks.

### Tools and setup
- C# 14 / .NET 10 SDK, standard library only; no NuGet package dependencies.
- Visual Studio Code, Visual Studio or any text editor (optional).
- Python 3 for the optional independent preflight, not for the C# deliverable.

Install the .NET 10 **SDK** if necessary, then extract the project and open a terminal in the `Task01-OrderService` folder. Run:

```sh
dotnet run --project OrderService.csproj
```

This single command builds the project, validates all 24 records, runs nine further test cases, checks the supplied JSON and writes evidence automatically. Windows PowerShell users may alternatively run `powershell -ExecutionPolicy Bypass -File .\run-all.ps1` or use the direct command above (recommended). Linux/macOS users may use `bash run-all.sh`. A successful run returns exit code 0; failures return 1. Use `dotnet --list-sdks` to confirm that a 10.x SDK is available.

### Original-to-output workflow
1. `Inputs/` retains the four supplied data/template files, unchanged. `Working/practice-data-working.csv` is a separate byte-for-byte working copy.
2. `ASSUMPTIONS.md` records the field types, units and assumed constraints before processing.
3. `Models/Order.cs` defines the typed model, `Required`, `Range`, `RegularExpression`, and JSON property names matching the original schema. Nullable properties distinguish missing data from default values.
4. `Program.cs` parses the working CSV with .NET's TextFieldParser, validates the typed objects with `Validator.TryValidateObject`, runs synthetic boundary and invalid-input cases, and cross-checks the mock JSON.
5. If all ten tests pass, `Output/validated-orders.json` contains the accepted orders with the original field names, original ID/status values, numeric totals and ISO dates. Nothing is silently imputed or rounded in the supplied records. Rejected synthetic cases are not added to the output.
6. `Evidence/validation-results.csv` follows the supplied template; `Evidence/csharp-test-log.txt` records the actual observed results after running C#. The runner replaces pending results automatically.

### Validation plan
| ID | Case | Expected |
|---|---|---|
| T01 | All 24 supplied rows | 24 accepted, 0 rejected |
| T02 | Missing customer ID | Rejected (required field) |
| T03 | Negative total | Rejected (range) |
| T04 | Unsupported status | Rejected (allowed status) |
| T05 | Missing total | Rejected (required field) |
| T06 | Invalid calendar date | Rejected (format/calendar) |
| T07 | Zero total | Accepted |
| T08 | Missing date | Rejected (required field) |
| T09 | Non-numeric total | Rejected (decimal parsing) |
| T10 | Supplied mock JSON | All 24 match the CSV models |

T02–T09 are synthetic variations of the first supplied row; the source files are not modified. The input dictionary does not specify a currency, uniqueness, status vocabulary, or business limits. See `ASSUMPTIONS.md` for the decisions made.

### Evidence status at packaging
C# execution completed successfully on macOS ARM64 using .NET 10.0.10. All 10 tests passed and 24 records were validated. See Evidence/csharp-test-log.txt.

**Independent data preflight completed:** `python check-data.py` actually ran and passed 10/10 checks on the supplied values and synthetic cases. `Evidence/python-preflight-results.csv` and `Evidence/python-preflight-log.txt` document that separate run. `Output/preview-orders-python.json` is an independently generated preview, not a C# result. The preflight mirrors the chosen rules for these specific test inputs; it does not establish C# compilation or full .NET decimal semantics.

### Limitations
Date-only ISO input is supported; timestamps are outside the assumed scope. Status values are case-sensitive and restricted to those observed. A fixed 24-record count is a Task 01 fixture assertion, not a general business rule. CSV parsing errors stop the run rather than repairing data. API endpoints, persistence, deployment and production rules are not included. No real customer data, credentials or dashboard screenshots are included.

### Final submission check
- [x] Typed model source and validation attributes provided.
- [x] Original inputs, working copy, assumptions, reproducible run instructions and preflight evidence included.
- [x] Execute C# and confirm the actual validation CSV, log and JSON output.
- [ ] Review generated evidence and upload the completed folder/ZIP or share a working repository link as requested by the internship portal.
