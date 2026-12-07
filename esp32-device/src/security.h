// Piezas de seguridad que dependen de la placa: contraseña de la consola en la NVS
// (PBKDF2-HMAC-SHA256 de mbedTLS), certificado de la central y mensajes de error TLS.
#pragma once

#include <cstdint>
#include <optional>
#include <string>

#include "mining/console_lock.h"

namespace device {

class MbedPasswordHasher : public mining::PasswordHasher {
public:
    std::string derive(const std::string& password, const std::string& salt, uint32_t iterations) override;
    // 16 bytes del generador aleatorio por hardware.
    std::string randomSalt() override;
};

// Contraseña guardada en la NVS (fuera de settings.json: config reset no la borra).
std::optional<mining::PasswordRecord> loadConsolePassword(uint32_t& failures);
bool saveConsolePassword(const mining::PasswordRecord& record);
void clearConsolePassword();
void saveConsoleFailures(uint32_t failures);

// Con PSRAM, los búferes de TLS (unos 40 KB por conexión) van a la PSRAM y no a la RAM interna.
void useExternalMemoryForTls();

// Resumen del certificado PEM de la autoridad: nombre, vencimiento y huella SHA-256.
// Devuelve false si no se puede leer.
bool describeCaCert(const std::string& pem, std::string& summary);

// Explicación de un código de error de mbedTLS o del socket (WiFiClientSecure::lastError).
std::string describeTlsError(int code, const std::string& host);

}  // namespace device
