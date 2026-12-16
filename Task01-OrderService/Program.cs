using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.Text;
using System.Text.Json;
using Microsoft.VisualBasic.FileIO;
using OrderService.Models;

// Run from the project directory: dotnet run --project OrderService.csproj
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentUICulture = CultureInfo.InvariantCulture;
Directory.CreateDirectory("Output");
Directory.CreateDirectory("Evidence");
var log = new List<string>();
var results = new List<string[]>();
var jsonOptions = new JsonSerializerOptions { WriteIndented = true };
string[] header = ["order_id", "customer_id", "total", "status", "created_date"];
void Log(string message) { log.Add(message); Console.WriteLine(message); }
List<string> Validate(Order model)
{
    var failures = new List<ValidationResult>();
    Validator.TryValidateObject(model, new ValidationContext(model), failures, true);
    return failures.Select(x => x.ErrorMessage ?? "Validation failed.").ToList();
}
(string[] errors, Order? model) Parse(string[] fields)
{
    if (fields.Length != 5) return (["Expected five fields."], null);
    var errors = new List<string>();
    decimal? total = null;
    DateOnly? date = null;
    if (!string.IsNullOrWhiteSpace(fields[2]))
    {
        if (decimal.TryParse(fields[2], NumberStyles.AllowLeadingSign | NumberStyles.AllowDecimalPoint,
            CultureInfo.InvariantCulture, out var amount)) total = amount;
        else errors.Add("total is not a valid decimal.");
    }
    if (!string.IsNullOrWhiteSpace(fields[4]))
    {
        if (DateOnly.TryParseExact(fields[4], "yyyy-MM-dd", CultureInfo.InvariantCulture,
            DateTimeStyles.None, out var parsed)) date = parsed;
        else errors.Add("created_date is not a valid ISO date (yyyy-MM-dd).");
    }
    if (errors.Count > 0) return (errors.ToArray(), null);
    var order = new Order { OrderId = fields[0], CustomerId = fields[1], Total = total,
        Status = fields[3], CreatedDate = date };
    return (Validate(order).ToArray(), order);
}
string Csv(string value) => "\"" + value.Replace("\"", "\"\"") + "\"";
void SaveResults()
{
    File.WriteAllLines("Evidence/validation-results.csv", new[] { "test_id,test_case,expected,observed,pass_fail,evidence" }
        .Concat(results.Select(r => string.Join(",", r.Select(Csv)))), new UTF8Encoding(false));
    File.WriteAllLines("Evidence/csharp-test-log.txt", log, new UTF8Encoding(false));
}
void Record(string id, string name, string expected, string observed, bool passed)
{
    var verdict = passed ? "PASS" : "FAIL";
    Log($"{id} | {verdict} | {name} | Expected: {expected} | Observed: {observed}");
    results.Add([id, name, expected, observed, verdict, $"Evidence/csharp-test-log.txt#{id}"]);
}
void Case(string id, string name, string[] fields, string? expectedError)
{
    var (errors, model) = Parse(fields);
    var expected = expectedError ?? "Accepted";
    var observed = errors.Length == 0 && model is not null ? "Accepted" : string.Join("; ", errors);
    var pass = expectedError is null ? errors.Length == 0 && model is not null : errors.Contains(expectedError);
    Record(id, name, expected, observed, pass);
}
try
{
    // Remove stale successful output so an unsuccessful rerun cannot be mistaken for current evidence.
    File.Delete("Output/validated-orders.json");
    Log("SWYNEX Task 01 | C# model validation | synthetic inputs only");
    Log($"Runtime: {Environment.Version} | UTC: {DateTimeOffset.UtcNow:O}");
    var orders = new List<Order>();
    var rejects = new List<string>();
    int count = 0;
    using (var parser = new TextFieldParser("Working/practice-data-working.csv"))
    {
        parser.TextFieldType = FieldType.Delimited;
        parser.SetDelimiters(",");
        parser.HasFieldsEnclosedInQuotes = true;
        parser.TrimWhiteSpace = false;
        if (!(parser.ReadFields() ?? []).SequenceEqual(header)) throw new InvalidDataException("Unexpected CSV header.");
        while (!parser.EndOfData)
        {
            var fields = parser.ReadFields() ?? [];
            count++;
            var (errors, model) = Parse(fields);
            if (errors.Length == 0 && model is not null) orders.Add(model);
            else rejects.Add($"Record {count}: {string.Join("; ", errors)}");
        }
    }
    foreach (var reject in rejects) Log(reject);
    Record("T01", "Normal input: supplied CSV", "24 accepted; 0 rejected",
        $"{orders.Count} accepted; {rejects.Count} rejected", count == 24 && orders.Count == 24 && rejects.Count == 0);
    // Explicitly synthetic variants of the first supplied record.
    Case("T02", "Missing customer_id", ["ORDER-0001", "", "637", "pending", "2026-01-01"], "customer_id is required.");
    Case("T03", "Negative total", ["ORDER-0001", "CUSTOMER-001", "-1", "pending", "2026-01-01"], "total must be nonnegative and within decimal range.");
    Case("T04", "Unsupported status", ["ORDER-0001", "CUSTOMER-001", "637", "cancelled", "2026-01-01"], "status must be open, pending or closed.");
    Case("T05", "Missing total", ["ORDER-0001", "CUSTOMER-001", "", "pending", "2026-01-01"], "total is required.");
    Case("T06", "Invalid calendar date", ["ORDER-0001", "CUSTOMER-001", "637", "pending", "2026-02-30"], "created_date is not a valid ISO date (yyyy-MM-dd).");
    Case("T07", "Zero total", ["ORDER-0001", "CUSTOMER-001", "0", "pending", "2026-01-01"], null);
    Case("T08", "Missing date", ["ORDER-0001", "CUSTOMER-001", "637", "pending", ""], "created_date is required.");
    Case("T09", "Non-numeric total", ["ORDER-0001", "CUSTOMER-001", "abc", "pending", "2026-01-01"], "total is not a valid decimal.");
    var mock = JsonSerializer.Deserialize<List<Order>>(File.ReadAllText("Inputs/mock-input.json")) ?? [];
    var match = mock.Count == orders.Count && mock.All(o => Validate(o).Count == 0) &&
        mock.Zip(orders).All(p => p.First.OrderId == p.Second.OrderId && p.First.CustomerId == p.Second.CustomerId &&
        p.First.Total == p.Second.Total && p.First.Status == p.Second.Status && p.First.CreatedDate == p.Second.CreatedDate);
    Record("T10", "Supplied mock JSON cross-check", "24 matching valid records", $"{mock.Count} JSON records; match={match}", match && mock.Count == 24);
    var passed = results.Count(r => r[4] == "PASS");
    if (passed == results.Count)
    {
        File.WriteAllText("Output/validated-orders.json", JsonSerializer.Serialize(orders, jsonOptions) + Environment.NewLine);
        Log($"Output: Output/validated-orders.json | {orders.Count} records");
    }
    Log($"Summary: {passed}/{results.Count} tests passed.");
    SaveResults();
    return passed == results.Count ? 0 : 1;
}
catch (Exception ex)
{
    Log($"Execution failed: {ex.GetType().Name}: {ex.Message}");
    SaveResults();
    return 1;
}
