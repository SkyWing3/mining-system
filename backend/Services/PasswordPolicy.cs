using MiningSystem.Domain;

namespace MiningSystem.Services;

// Length first (NIST SP 800-63B), plus letters and digits, no well-known passwords and nothing taken
// from the account itself. The web shows the same rules before sending the form.
public static class PasswordPolicy
{
    public const int MinLength = 10;
    public const int MaxLength = 128;

    // Lower-case; compared after removing spaces, dashes, dots and underscores.
    private static readonly HashSet<string> Common =
    [
        "password1", "password12", "password123", "password1234", "passw0rd123", "contraseña1", "contraseña123",
        "contrasena1", "contrasena123", "qwerty123", "qwerty1234", "qwertyuiop1", "asdfghjkl1", "1q2w3e4r5t",
        "1qaz2wsx3edc", "abc1234567", "abcd123456", "a123456789", "admin12345", "admin123456", "administrador1",
        "iloveyou123", "welcome123", "bienvenido1", "bienvenido123", "mineria123", "minería123", "mining12345",
        "supervisor1", "supervisor123", "usuario1234", "changeme123", "letmein1234", "bolivia2026", "bolivia123",
    ];

    public static void Validate(string password, string email, string name)
    {
        if (password.Length < MinLength || password.Length > MaxLength)
            throw DomainException.Invalid($"La contraseña debe tener entre {MinLength} y {MaxLength} caracteres.");
        if (!password.Any(char.IsLetter) || !password.Any(char.IsDigit))
            throw DomainException.Invalid("La contraseña debe combinar letras y números.");
        var simplified = Simplify(password);
        if (Common.Contains(simplified) || simplified.Distinct().Count() < 4)
            throw DomainException.Invalid("Esa contraseña es demasiado común. Elige otra.");
        var account = Simplify(email.Split('@')[0]);
        if (account.Length >= 4 && simplified.Contains(account))
            throw DomainException.Invalid("La contraseña no puede contener tu correo.");
        foreach (var part in name.Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(Simplify).Where(x => x.Length >= 5))
        {
            if (simplified.Contains(part)) throw DomainException.Invalid("La contraseña no puede contener tu nombre.");
        }
    }

    private static string Simplify(string value) =>
        new(value.ToLowerInvariant().Where(c => c is not (' ' or '-' or '.' or '_')).ToArray());
}
