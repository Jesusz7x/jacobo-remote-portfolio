using System.Data;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);
var connection = new NpgsqlConnectionStringBuilder {
    Host = "database", Database = "equipo", Username = "equipo",
    Password = Environment.GetEnvironmentVariable("POSTGRES_PASSWORD")
};
builder.Services.AddSingleton(NpgsqlDataSource.Create(connection.ConnectionString));
var app = builder.Build();
app.MapGet("/health", () => Results.Ok());
app.MapGet("/alerts", async (int threshold, NpgsqlDataSource database, CancellationToken cancellation) => {
    if (threshold < 0) return Results.BadRequest();
    await using var query = database.CreateCommand("""
        SELECT warehouse, sku, quantity FROM operations_inventorybalance
        WHERE quantity <= $1 ORDER BY quantity, warehouse, sku LIMIT 501
        """);
    query.Parameters.Add(new NpgsqlParameter<int> { TypedValue = threshold });
    await using var reader = await query.ExecuteReaderAsync(cancellation);
    var rows = new List<Balance>();
    while (await reader.ReadAsync(cancellation))
        rows.Add(new Balance(reader.GetString(0), reader.GetString(1), reader.GetInt64(2)));
    return Results.Ok(new { rows = rows.Take(500), truncated = rows.Count > 500 });
});
app.Run();

record Balance(string Warehouse, string Sku, long Quantity);
