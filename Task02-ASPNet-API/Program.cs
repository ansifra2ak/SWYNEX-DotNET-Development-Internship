using System.Collections.Concurrent;
using System.ComponentModel.DataAnnotations;
using System.Text.Json;
using OrderService.Models;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);
var seedPath = Path.Combine(app.Environment.ContentRootPath, "Working", "baseline-orders.json");
var seed = JsonSerializer.Deserialize<List<Order>>(File.ReadAllText(seedPath), json)
    ?? throw new InvalidDataException("Baseline must be a JSON array.");
var orders = new ConcurrentDictionary<string, Order>(StringComparer.Ordinal);
foreach (var order in seed)
{
    if (Validate(order).Count != 0 || !orders.TryAdd(order.OrderId!, order))
        throw new InvalidDataException("Baseline contains an invalid or duplicate order.");
}

app.MapGet("/", () => Results.Ok(new { service = "SWYNEX Task 02 Order Service", storage = "in-memory", endpoints = new[] { "GET /api/orders", "GET /api/orders/{id}", "POST /api/orders", "PUT /api/orders/{id}", "DELETE /api/orders/{id}" } }));
app.MapGet("/health", () => Results.Ok(new { status = "ok" }));
app.MapGet("/api/orders", () => Results.Ok(orders.Values.OrderBy(o => o.OrderId, StringComparer.Ordinal).ToArray()));
app.MapGet("/api/orders/{id}", (string id) => orders.TryGetValue(id, out var order)
    ? Results.Ok(order) : Missing(id));
app.MapPost("/api/orders", async (HttpRequest request) =>
{
    var (order, error) = await ReadOrder(request, json);
    if (error is not null) return error;
    if (!orders.TryAdd(order!.OrderId!, order))
        return Results.Conflict(new { error = "order_id already exists." });
    return Results.Created("/api/orders/" + Uri.EscapeDataString(order.OrderId!), order);
});
app.MapPut("/api/orders/{id}", async (string id, HttpRequest request) =>
{
    var (order, error) = await ReadOrder(request, json);
    if (error is not null) return error;
    if (!string.Equals(id, order!.OrderId, StringComparison.Ordinal))
        return Results.BadRequest(new { error = "Route id must match order_id." });
    while (orders.TryGetValue(id, out var previous))
    {
        if (orders.TryUpdate(id, order, previous)) return Results.Ok(order);
    }
    return Missing(id);
});
app.MapDelete("/api/orders/{id}", (string id) => orders.TryRemove(id, out _)
    ? Results.NoContent() : Missing(id));
app.Run();

static IResult Missing(string id) => Results.NotFound(new { error = "Order not found.", order_id = id });

static List<ValidationResult> Validate(Order order)
{
    var errors = new List<ValidationResult>();
    Validator.TryValidateObject(order, new ValidationContext(order), errors, true);
    return errors;
}

static async Task<(Order? Order, IResult? Error)> ReadOrder(HttpRequest request, JsonSerializerOptions json)
{
    if (!request.HasJsonContentType())
        return (null, Results.Json(new { error = "Use application/json." }, statusCode: 415));
    Order? order;
    try { order = await JsonSerializer.DeserializeAsync<Order>(request.Body, json, request.HttpContext.RequestAborted); }
    catch (JsonException) { return (null, Results.BadRequest(new { error = "Invalid or empty JSON; use a decimal total and ISO yyyy-MM-dd date." })); }
    if (order is null) return (null, Results.BadRequest(new { error = "An order object is required." }));
    var errors = Validate(order);
    if (errors.Count > 0)
        return (null, Results.BadRequest(new { errors = errors.Select(e => e.ErrorMessage).ToArray() }));
    return (order, null);
}
