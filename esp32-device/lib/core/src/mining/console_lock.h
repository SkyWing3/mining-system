// Contraseña de la consola serie.
//
// Con una contraseña guardada, la consola arranca bloqueada: solo responde help,
// status y unlock. Se vuelve a bloquear tras 5 minutos sin comandos o con lock.
// Los intentos fallidos se cuentan en la flash, así que reiniciar no borra la
// espera: 3 errores imponen 30 s, y la espera se duplica con cada error hasta 15 min.
#pragma once

#include <cstdint>
#include <functional>
#include <optional>
#include <string>

#include "mining/types.h"

namespace mining {

constexpr size_t kMinConsolePassword = 8;
constexpr size_t kMaxConsolePassword = 64;
constexpr Millis kConsoleIdleLockMs = 5 * 60 * 1000;

// Hash guardado de la contraseña (PBKDF2-HMAC-SHA256 en la placa).
struct PasswordRecord {
    std::string salt;
    std::string hash;
    uint32_t iterations = 0;
};

// Derivación de la clave y sal aleatoria; en la placa usa mbedTLS y el generador por hardware.
class PasswordHasher {
public:
    virtual ~PasswordHasher() = default;
    virtual std::string derive(const std::string& password, const std::string& salt, uint32_t iterations) = 0;
    virtual std::string randomSalt() = 0;
};

// Validación del largo de una contraseña nueva; vacío si es válida.
std::string consolePasswordProblem(const std::string& password);

// Esperas tras los intentos fallidos: 0 hasta el tercero, luego 30 s, 60 s... hasta 15 min.
Millis consoleLockoutMs(uint32_t failures);

class ConsoleLock {
public:
    // Guarda el número de intentos fallidos (se llama antes de comprobar la contraseña).
    using SaveFailures = std::function<void(uint32_t)>;

    ConsoleLock(PasswordHasher& hasher, MonotonicClock clock, SaveFailures saveFailures, uint32_t iterations = 20000);

    // Estado al arrancar: la contraseña guardada (si hay) y los fallos anteriores.
    void load(std::optional<PasswordRecord> record, uint32_t failures);

    bool hasPassword() const { return record_.has_value(); }
    // Sin contraseña la consola siempre está abierta. Aplica el bloqueo por inactividad.
    bool unlocked();
    // Un comando aceptado mantiene abierta la sesión.
    void touch();
    void lock() { open_ = false; }

    enum class Result { Unlocked, Wrong, Wait, NoPassword };
    // waitMs indica cuánto falta para poder intentar de nuevo (con Wait o tras un Wrong).
    Result unlock(const std::string& password, Millis& waitMs);

    // Requiere la consola abierta. Devuelve el registro a guardar o el problema.
    bool setPassword(const std::string& password, PasswordRecord& out, std::string& error);
    void clearPassword();

    uint32_t failures() const { return failures_; }

private:
    PasswordHasher& hasher_;
    MonotonicClock clock_;
    SaveFailures saveFailures_;
    uint32_t iterations_;
    std::optional<PasswordRecord> record_;
    uint32_t failures_ = 0;
    Millis blockedUntil_ = 0;
    Millis lastUse_ = 0;
    bool open_ = true;
};

// Comparación en tiempo constante, para no revelar cuántos bytes coinciden.
bool sameSecret(const std::string& a, const std::string& b);

}  // namespace mining
