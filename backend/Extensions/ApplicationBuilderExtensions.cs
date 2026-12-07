using System.Net.Sockets;
using Microsoft.EntityFrameworkCore;
using MiningSystem.Data;
using MySql.Data.MySqlClient;
using MiningSystem.Middleware;
using MiningSystem.Realtime;

namespace MiningSystem.Extensions;

public static class ApplicationBuilderExtensions
{
    // Applies migrations and runs one-off commands. Returns true when the process should exit.
    public static async Task<bool> PrepareDatabaseAsync(this WebApplication app)
    {
        using var scope = app.Services.CreateScope();
        var db = scope.ServiceProvider.GetRequiredService<MiningDb>();
        if (app.Configuration["export-schema"] is { } schemaPath)
        {
            await File.WriteAllTextAsync(schemaPath, db.Database.GenerateCreateScript());
            return true;
        }
        await MigrateWhenReachableAsync(db, app.Logger);
        if (app.Configuration["import-legacy"] is { } importPath)
        {
            await LegacyImport.Run(db, importPath);
            return true;
        }
        return false;
    }

    // After a reboot Docker restarts every container at once and ignores depends_on,
    // so MySQL may not be accepting connections yet: wait for it instead of failing.
    private static async Task MigrateWhenReachableAsync(MiningDb db, ILogger logger)
    {
        var deadline = DateTime.UtcNow.AddMinutes(3);
        while (true)
        {
            try
            {
                await db.Database.MigrateAsync();
                return;
            }
            catch (MySqlException e) when (e.InnerException is SocketException && DateTime.UtcNow < deadline)
            {
                logger.LogWarning("MySQL todavía no acepta conexiones ({Reason}); reintento en 3 s.", e.InnerException.Message);
                await Task.Delay(TimeSpan.FromSeconds(3));
            }
        }
    }

    public static WebApplication UseMining(this WebApplication app)
    {
        app.UseExceptionHandler();
        app.UseForwardedHeaders();
        app.UseCors();
        app.UseMiddleware<RequestGuardMiddleware>();
        app.UseWebSockets(new WebSocketOptions { KeepAliveInterval = TimeSpan.FromSeconds(20) });
        app.UseAuthentication();
        app.UseAuthorization();
        app.UseRateLimiter();

        if (app.Environment.IsDevelopment()) app.MapOpenApi();
        app.MapGet("/health", () => Results.Ok(new { status = "ok", service = "Mining System" }));
        app.MapControllers();
        app.MapHub<MiningHub>("/hubs/mining", hub => hub.CloseOnAuthenticationExpiration = true);
        app.MapGet("/ws/device", (HttpContext context, DeviceSocketHandler handler) => handler.HandleAsync(context))
            .RequireRateLimiting(RateLimitPolicies.DeviceSocket);
        app.Map("/api/{**path}", () => Results.NotFound(new { message = "Ruta no encontrada." }));

        // The compiled React app, when it is served by the same process (scripts/serve.sh).
        if (Directory.Exists(Path.Combine(app.Environment.ContentRootPath, "wwwroot")))
        {
            app.UseDefaultFiles();
            app.UseStaticFiles();
            app.MapFallbackToFile("index.html");
        }
        return app;
    }
}
