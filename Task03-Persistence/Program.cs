using System.ComponentModel.DataAnnotations;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using Microsoft.Data.Sqlite;
using OrderService.Data;
using OrderService.Models;

var seedOnly = args.Contains("--seed");
var builder = WebApplication.CreateBuilder(args.Where(a => a != "--seed").ToArray());
builder.Services.AddDbContext<OrderDbContext>(o => o.UseSqlite(OrderDbContext.ConnectionString));
var app = builder.Build();
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);

// Schema changes are applied explicitly by dotnet ef database update, not at API startup.
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<OrderDbContext>();
    if ((await db.Database.GetPendingMigrationsAsync()).Any() || !(await db.Database.GetAppliedMigrationsAsync()).Any())
        throw new InvalidOperationException("Apply the reviewed EF migration before starting the API.");
    if (seedOnly)
    {
        if (await db.Orders.AnyAsync()) throw new InvalidOperationException("Seed requires an empty Orders table; refusing to overwrite existing records.");
        var path = Path.Combine(app.Environment.ContentRootPath, "Working", "baseline-orders.json");
        var seed = JsonSerializer.Deserialize<List<Order>>(File.ReadAllText(path), json)
            ?? throw new InvalidDataException("Expected a JSON array.");
        if (seed.Count != 24 || seed.Any(o => Validate(o).Count != 0) || seed.Select(o => o.OrderId).Distinct(StringComparer.Ordinal).Count() != seed.Count)
            throw new InvalidDataException("Invalid baseline; expected 24 unique valid orders.");
        db.Orders.AddRange(seed);
        await db.SaveChangesAsync();
        Console.WriteLine($"Seeded {seed.Count} orders using EF Core.");
        return;
    }
}
app.MapGet("/", () => Results.Ok(new { service = "SWYNEX Task 03 Order Service", storage = "SQLite / EF Core", endpoints = new[] { "GET /api/orders", "GET /api/orders/{id}", "POST /api/orders", "PUT /api/orders/{id}", "DELETE /api/orders/{id}" } }));
app.MapGet("/health", async (OrderDbContext db) => { await db.Orders.CountAsync(); return Results.Ok(new { status = "ok", storage = "sqlite" }); });
app.MapGet("/api/orders", async (OrderDbContext db) => Results.Ok(await db.Orders.AsNoTracking().OrderBy(o => o.OrderId).ToListAsync()));
app.MapGet("/api/orders/{id}", async (string id, OrderDbContext db) => await db.Orders.FindAsync(id) is Order order ? Results.Ok(order) : Missing(id));
app.MapPost("/api/orders", async (HttpRequest request, OrderDbContext db) =>
{
    var (order, error) = await ReadOrder(request, json);
    if (error is not null) return error;
    if (await db.Orders.AnyAsync(o => o.OrderId == order!.OrderId)) return Results.Conflict(new { error = "order_id already exists." });
    db.Orders.Add(order!);
    try { await db.SaveChangesAsync(); }
    catch (DbUpdateException ex) when (ex.InnerException is SqliteException { SqliteExtendedErrorCode: 1555 or 2067 })
    { return Results.Conflict(new { error = "order_id already exists." }); }
    return Results.Created("/api/orders/" + Uri.EscapeDataString(order!.OrderId!), order);
});
app.MapPut("/api/orders/{id}", async (string id, HttpRequest request, OrderDbContext db) =>
{
    var (order, error) = await ReadOrder(request, json);
    if (error is not null) return error;
    if (!string.Equals(id, order!.OrderId, StringComparison.Ordinal)) return Results.BadRequest(new { error = "Route id must match order_id." });
    var previous = await db.Orders.FindAsync(id);
    if (previous is null) return Missing(id);
    db.Entry(previous).CurrentValues.SetValues(order);
    await db.SaveChangesAsync();
    return Results.Ok(order);
});
app.MapDelete("/api/orders/{id}", async (string id, OrderDbContext db) =>
{
    var order = await db.Orders.FindAsync(id);
    if (order is null) return Missing(id);
    db.Orders.Remove(order);
    await db.SaveChangesAsync();
    return Results.NoContent();
});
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
