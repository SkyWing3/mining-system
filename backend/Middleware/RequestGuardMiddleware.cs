using Microsoft.Extensions.Options;
using MiningSystem.Configuration;

namespace MiningSystem.Middleware;

// Origin allow-list for the API and hub, plus a custom header that blocks cross-site form posts
// carrying session cookies. Device uploads authenticate with X-Device-Key instead of cookies.
// It also refuses plain HTTP when Mining:RequireHttps is on and adds the security headers.
public sealed class RequestGuardMiddleware(RequestDelegate next, IOptions<MiningOptions> options)
{
    public const string ClientHeader = "X-Mining-Client";
    public const string WebClient = "web";

    // The compiled web app only loads its own files; React styles go through the CSSOM, not inline markup.
    public const string AppContentSecurityPolicy =
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; " +
        "connect-src 'self'; media-src 'self' blob:; worker-src 'none'; object-src 'none'; base-uri 'self'; " +
        "form-action 'self'; frame-ancestors 'none'";
    public const string ApiContentSecurityPolicy = "default-src 'none'; frame-ancestors 'none'";
    public const string PermissionsPolicy = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()";

    public async Task InvokeAsync(HttpContext context)
    {
        var request = context.Request;
        var isApi = request.Path.StartsWithSegments("/api");
        var isDeviceApi = request.Path.StartsWithSegments("/api/device");
        var isRealtime = request.Path.StartsWithSegments("/hubs") || request.Path.StartsWithSegments("/ws");

        switch (TransportPolicy.Evaluate(options.Value.RequireHttps, request.IsHttps, request.Path, request.Method))
        {
            case TransportDecision.Redirect:
                context.Response.Redirect($"https://{request.Host.Host}{request.PathBase}{request.Path}{request.QueryString}", permanent: true);
                return;
            case TransportDecision.Reject:
                context.Response.StatusCode = StatusCodes.Status403Forbidden;
                await context.Response.WriteAsJsonAsync(new { message = "La central solo acepta conexiones cifradas (HTTPS y WSS)." });
                return;
        }

        var origin = request.Headers.Origin.ToString();
        if ((isApi || request.Path.StartsWithSegments("/hubs")) && origin.Length > 0 && !IsAllowedOrigin(request, origin))
        {
            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            return;
        }
        var mutation = !HttpMethods.IsGet(request.Method) && !HttpMethods.IsHead(request.Method) && !HttpMethods.IsOptions(request.Method);
        if (isApi && !isDeviceApi && mutation && request.Headers[ClientHeader] != WebClient)
        {
            context.Response.StatusCode = StatusCodes.Status403Forbidden;
            await context.Response.WriteAsJsonAsync(new { message = "Solicitud no autorizada." });
            return;
        }

        var headers = context.Response.Headers;
        headers.XContentTypeOptions = "nosniff";
        headers["Referrer-Policy"] = "same-origin";
        headers.XFrameOptions = "DENY";
        headers.ContentSecurityPolicy = isApi || isRealtime ? ApiContentSecurityPolicy : AppContentSecurityPolicy;
        headers["Permissions-Policy"] = PermissionsPolicy;
        headers["Cross-Origin-Opener-Policy"] = "same-origin";
        headers["Cross-Origin-Resource-Policy"] = "same-origin";
        // Only over TLS: a browser ignores HSTS received in clear text.
        if (request.IsHttps) headers.StrictTransportSecurity = "max-age=15552000";
        if (isApi) headers.CacheControl = "no-store";
        await next(context);
    }

    private bool IsAllowedOrigin(HttpRequest request, string origin) =>
        origin == $"{request.Scheme}://{request.Host}" ||
        options.Value.EffectiveOrigins.Contains(origin, StringComparer.OrdinalIgnoreCase);
}

public enum TransportDecision
{
    Allow,
    Redirect,
    Reject,
}

public static class TransportPolicy
{
    // With RequireHttps, page loads in clear text are redirected and everything else is refused,
    // so neither session cookies nor device credentials travel unencrypted. /health stays open for
    // the container health checks, which call the process directly.
    public static TransportDecision Evaluate(bool requireHttps, bool isHttps, PathString path, string method)
    {
        if (!requireHttps || isHttps || path.StartsWithSegments("/health")) return TransportDecision.Allow;
        var page = (HttpMethods.IsGet(method) || HttpMethods.IsHead(method)) &&
                   !path.StartsWithSegments("/api") && !path.StartsWithSegments("/hubs") && !path.StartsWithSegments("/ws");
        return page ? TransportDecision.Redirect : TransportDecision.Reject;
    }
}
