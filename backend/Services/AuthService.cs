using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Options;
using MiningSystem.Configuration;
using MiningSystem.Data;
using MiningSystem.Domain;
using MiningSystem.DTOs;
using MiningSystem.Realtime;

namespace MiningSystem.Services;

public sealed class AuthService(
    MiningDb db,
    PasswordHasher<User> hasher,
    MutationLock mutations,
    LiveSessions sessions,
    IOptions<MiningOptions> options,
    ILogger<AuthService> logger,
    TimeProvider time)
{
    // Verifying against a fixed hash keeps unknown e-mails as slow as wrong passwords.
    private static readonly Lazy<string> DummyHash = new(() => new PasswordHasher<User>().HashPassword(new User(), Guid.NewGuid().ToString()));

    public async Task<bool> IsSetupRequiredAsync(CancellationToken cancellationToken) => !await db.Users.AnyAsync(cancellationToken);

    public async Task<User> SetupAsync(SetupRequest request, CancellationToken cancellationToken)
    {
        using var _ = await mutations.AcquireAsync(cancellationToken);
        if (await db.Users.AnyAsync(cancellationToken)) throw DomainException.Conflict("La cuenta inicial ya fue creada.");
        var name = UserService.NormalizeName(request.Name);
        var email = UserService.NormalizeEmail(request.Email);
        PasswordPolicy.Validate(request.Password, email, name);
        var now = time.UtcNow();
        var user = new User { Name = name, Email = email, Role = Roles.Admin, CreatedAt = now };
        user.PasswordHash = hasher.HashPassword(user, request.Password);
        db.Users.Add(user);
        db.Audit(user.Name, "Configuró el sistema y creó la cuenta de administración.", now);
        await db.SaveChangesAsync(cancellationToken);
        return user;
    }

    public async Task<User> LoginAsync(LoginRequest request, string? address, CancellationToken cancellationToken)
    {
        var email = UserService.NormalizeEmail(request.Email);
        var user = await db.Users.FirstOrDefaultAsync(x => x.Email == email, cancellationToken);
        var now = time.UtcNow();
        // A locked account does not check passwords, so guessing stops for the whole period.
        if (user is { Active: true, LockedUntil: { } lockedUntil } && lockedUntil > now)
            throw DomainException.Locked(LockedMessage(lockedUntil, now));

        var result = hasher.VerifyHashedPassword(user ?? new User(), user?.PasswordHash ?? DummyHash.Value, request.Password);
        if (user is null || !user.Active || result == PasswordVerificationResult.Failed)
        {
            logger.LogWarning("Failed sign-in for {Email} from {Address}", email, address ?? "unknown");
            if (user is { Active: true }) await RegisterFailureAsync(user, now, address, cancellationToken);
            throw DomainException.Unauthorized("Correo o contraseña incorrectos.");
        }
        if (user.Role == Roles.Miner)
            throw DomainException.Forbidden("Las cuentas de mineros se utilizan en las manillas. El panel requiere un supervisor o administrador.");

        if (result == PasswordVerificationResult.SuccessRehashNeeded) user.PasswordHash = hasher.HashPassword(user, request.Password);
        user.FailedLogins = 0;
        user.LockedUntil = null;
        db.Audit(user.Name, $"Inició sesión desde {address ?? "una dirección desconocida"}.", now);
        await db.SaveChangesAsync(cancellationToken);
        return user;
    }

    public async Task<User> GetAsync(string userId, CancellationToken cancellationToken) =>
        await FindAsync(userId, cancellationToken) ?? throw DomainException.Unauthorized("Tu sesión ha terminado. Inicia sesión nuevamente.");

    public Task<User?> FindAsync(string userId, CancellationToken cancellationToken) =>
        db.Users.AsNoTracking().FirstOrDefaultAsync(x => x.Id == userId, cancellationToken);

    public async Task LogoutAsync(string userId, CancellationToken cancellationToken)
    {
        var user = await db.Users.FirstOrDefaultAsync(x => x.Id == userId, cancellationToken);
        if (user is null) return;
        user.SessionVersion = User.NewSessionVersion();
        db.Audit(user.Name, "Cerró sesión.", time.UtcNow());
        await db.SaveChangesAsync(cancellationToken);
        sessions.Revoke(user.Id);
    }

    public async Task<User> ChangePasswordAsync(string userId, PasswordRequest request, CancellationToken cancellationToken)
    {
        var user = await db.Users.FirstOrDefaultAsync(x => x.Id == userId, cancellationToken)
            ?? throw DomainException.Unauthorized("Tu sesión ha terminado. Inicia sesión nuevamente.");
        if (hasher.VerifyHashedPassword(user, user.PasswordHash, request.CurrentPassword) == PasswordVerificationResult.Failed)
            throw DomainException.Invalid("La contraseña actual es incorrecta.");
        if (request.NewPassword == request.CurrentPassword)
            throw DomainException.Invalid("La nueva contraseña debe ser distinta de la actual.");
        PasswordPolicy.Validate(request.NewPassword, user.Email, user.Name);
        user.PasswordHash = hasher.HashPassword(user, request.NewPassword);
        user.SessionVersion = User.NewSessionVersion();
        db.Audit(user.Name, "Cambió su contraseña.", time.UtcNow());
        await db.SaveChangesAsync(cancellationToken);
        sessions.Revoke(user.Id);
        return user;
    }

    private async Task RegisterFailureAsync(User user, DateTime now, string? address, CancellationToken cancellationToken)
    {
        var security = options.Value.Security;
        user.FailedLogins++;
        if (user.FailedLogins < security.MaxFailedLogins)
        {
            await db.SaveChangesAsync(cancellationToken);
            return;
        }
        user.FailedLogins = 0;
        user.LockedUntil = now.AddMinutes(security.LockoutMinutes);
        db.Audit(user.Name, $"Cuenta bloqueada {security.LockoutMinutes} min tras {security.MaxFailedLogins} intentos fallidos de inicio de sesión (último desde {address ?? "una dirección desconocida"}).", now);
        await db.SaveChangesAsync(cancellationToken);
        logger.LogWarning("Account {Email} locked until {LockedUntil}", user.Email, user.LockedUntil);
        throw DomainException.Locked(LockedMessage(user.LockedUntil.Value, now));
    }

    private static string LockedMessage(DateTime lockedUntil, DateTime now)
    {
        var minutes = Math.Max(1, (int)Math.Ceiling((lockedUntil - now).TotalMinutes));
        return $"Cuenta bloqueada por intentos fallidos. Intenta de nuevo en {minutes} min o pide a un administrador que la desbloquee.";
    }
}
