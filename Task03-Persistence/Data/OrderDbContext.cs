using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;
using Microsoft.Data.Sqlite;
using OrderService.Models;

namespace OrderService.Data;

public sealed class OrderDbContext(DbContextOptions<OrderDbContext> options) : DbContext(options)
{
    public DbSet<Order> Orders => Set<Order>();
    public static string ConnectionString => new SqliteConnectionStringBuilder
    {
        DataSource = Environment.GetEnvironmentVariable("ORDER_DB_PATH")
            ?? Path.GetFullPath(Path.Combine("Output", "orders.db")),
        Pooling = false
    }.ToString();

    protected override void OnModelCreating(ModelBuilder builder)
    {
        var order = builder.Entity<Order>();
        order.ToTable("Orders", t =>
        {
            t.HasCheckConstraint("CK_Orders_Status", "status IN ('open','pending','closed')");
            t.HasCheckConstraint("CK_Orders_Total", "CAST(total AS NUMERIC) >= 0");
            t.HasCheckConstraint("CK_Orders_ID", "length(trim(order_id)) > 0");
            t.HasCheckConstraint("CK_Orders_Customer", "length(trim(customer_id)) > 0");
        });
        order.HasKey(o => o.OrderId);
        order.Property(o => o.OrderId).HasColumnName("order_id").ValueGeneratedNever().IsRequired();
        order.Property(o => o.CustomerId).HasColumnName("customer_id").IsRequired();
        order.Property(o => o.Total).HasColumnName("total").HasColumnType("TEXT").IsRequired();
        order.Property(o => o.Status).HasColumnName("status").IsRequired();
        order.Property(o => o.CreatedDate).HasColumnName("created_date").IsRequired();
    }
}

public sealed class OrderDbContextFactory : IDesignTimeDbContextFactory<OrderDbContext>
{
    public OrderDbContext CreateDbContext(string[] args) => new(
        new DbContextOptionsBuilder<OrderDbContext>().UseSqlite(OrderDbContext.ConnectionString).Options);
}
