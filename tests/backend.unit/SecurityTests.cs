using Microsoft.AspNetCore.Http;
using MiningSystem.Domain;
using MiningSystem.Middleware;
using MiningSystem.Realtime;
using MiningSystem.Services;

namespace MiningSystem.UnitTests;

public sealed class SecurityTests
{
    [Theory]
    [InlineData("Integration-Test-2026!")]
    [InlineData("galeria norte 4 refugio")]
    [InlineData("Browser-Test-2026!-new")]
    public void PasswordPolicyAcceptsLongMixedPasswords(string password) =>
        PasswordPolicy.Validate(password, "admin@test.invalid", "Test Administrator");

    [Theory]
    [InlineData("corta1", "entre 10 y 128")]
    [InlineData("solamenteletras", "letras y números")]
    [InlineData("1234567890123", "letras y números")]
    [InlineData("Password123", "común")]
    [InlineData("contraseña-123", "común")]
    [InlineData("aaaa1111aaaa", "común")]
    [InlineData("javier.mamani2026", "correo")]
    [InlineData("Supervisor-Quispe-9", "nombre")]
    public void PasswordPolicyRejectsWeakPasswords(string password, string reason)
    {
        var error = Assert.Throws<DomainException>(() => PasswordPolicy.Validate(password, "javier.mamani@mina.bo", "Rosa Quispe"));
        Assert.Equal(DomainErrorKind.Invalid, error.Kind);
        Assert.Contains(reason, error.Message);
    }

    [Theory]
    [InlineData(false, false, "/api/devices", "POST", TransportDecision.Allow)]
    [InlineData(true, true, "/ws/device", "GET", TransportDecision.Allow)]
    [InlineData(true, false, "/health", "GET", TransportDecision.Allow)]
    [InlineData(true, false, "/", "GET", TransportDecision.Redirect)]
    [InlineData(true, false, "/mensajes", "HEAD", TransportDecision.Redirect)]
    [InlineData(true, false, "/api/auth/login", "POST", TransportDecision.Reject)]
    [InlineData(true, false, "/api/auth/status", "GET", TransportDecision.Reject)]
    [InlineData(true, false, "/ws/device", "GET", TransportDecision.Reject)]
    [InlineData(true, false, "/hubs/mining", "GET", TransportDecision.Reject)]
    [InlineData(true, false, "/api/device/voice", "POST", TransportDecision.Reject)]
    public void PlainHttpIsRedirectedOrRefusedWhenTlsIsRequired(bool requireHttps, bool isHttps, string path, string method, TransportDecision expected) =>
        Assert.Equal(expected, TransportPolicy.Evaluate(requireHttps, isHttps, new PathString(path), method));

    [Fact]
    public void FrameBudgetAllowsBurstsButStopsFloods()
    {
        var budget = new FrameBudget(10, 0);
        // Burst of four seconds' worth, then nothing more until tokens refill.
        for (var i = 0; i < 40; i++) Assert.True(budget.TryTake(0));
        Assert.False(budget.TryTake(0));
        Assert.True(budget.TryTake(100));
        Assert.False(budget.TryTake(100));
        // A steady 10 frames per second never runs out.
        var steady = new FrameBudget(10, 0);
        for (var ms = 0; ms < 60_000; ms += 100) Assert.True(steady.TryTake(ms));
    }
}
