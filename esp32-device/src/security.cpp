#include "security.h"

#include <Arduino.h>
#include <Preferences.h>
#include <esp_heap_caps.h>
#include <esp_random.h>
#include <mbedtls/error.h>
#include <mbedtls/md.h>
#include <mbedtls/pem.h>
#include <mbedtls/pkcs5.h>
#include <mbedtls/platform.h>
#include <mbedtls/sha256.h>
#include <mbedtls/ssl.h>
#include <mbedtls/x509.h>
#include <mbedtls/x509_crt.h>

#include <cstdio>

namespace device {

namespace {
constexpr const char* kNamespace = "console";
constexpr size_t kSaltBytes = 16;
constexpr size_t kHashBytes = 32;

void* tlsCalloc(size_t count, size_t size) {
    // Large TLS buffers go to PSRAM; small or failed requests fall back to internal RAM.
    void* memory = count * size >= 512 ? heap_caps_calloc(count, size, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) : nullptr;
    return memory != nullptr ? memory : heap_caps_calloc(count, size, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
}
}  // namespace

std::string MbedPasswordHasher::derive(const std::string& password, const std::string& salt, uint32_t iterations) {
    unsigned char output[kHashBytes];
    mbedtls_md_context_t context;
    mbedtls_md_init(&context);
    int result = mbedtls_md_setup(&context, mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), 1);
    if (result == 0) {
        result = mbedtls_pkcs5_pbkdf2_hmac(&context, reinterpret_cast<const unsigned char*>(password.data()), password.size(),
                                           reinterpret_cast<const unsigned char*>(salt.data()), salt.size(), iterations, kHashBytes,
                                           output);
    }
    mbedtls_md_free(&context);
    // An empty hash never matches a stored one.
    return result == 0 ? std::string(reinterpret_cast<char*>(output), kHashBytes) : std::string();
}

std::string MbedPasswordHasher::randomSalt() {
    unsigned char salt[kSaltBytes];
    esp_fill_random(salt, sizeof salt);
    return std::string(reinterpret_cast<char*>(salt), sizeof salt);
}

std::optional<mining::PasswordRecord> loadConsolePassword(uint32_t& failures) {
    Preferences preferences;
    failures = 0;
    // Read-write so the namespace exists from the first boot (read-only fails noisily without it).
    if (!preferences.begin(kNamespace, false)) return std::nullopt;
    mining::PasswordRecord record;
    record.iterations = preferences.getUInt("iter", 0);
    char salt[kSaltBytes], hash[kHashBytes];
    bool complete = record.iterations > 0 && preferences.getBytes("salt", salt, sizeof salt) == sizeof salt &&
                    preferences.getBytes("hash", hash, sizeof hash) == sizeof hash;
    failures = preferences.getUInt("fails", 0);
    preferences.end();
    if (!complete) return std::nullopt;
    record.salt.assign(salt, sizeof salt);
    record.hash.assign(hash, sizeof hash);
    return record;
}

bool saveConsolePassword(const mining::PasswordRecord& record) {
    Preferences preferences;
    if (!preferences.begin(kNamespace, false)) return false;
    bool ok = preferences.putBytes("salt", record.salt.data(), record.salt.size()) == record.salt.size() &&
              preferences.putBytes("hash", record.hash.data(), record.hash.size()) == record.hash.size() &&
              preferences.putUInt("iter", record.iterations) == sizeof(uint32_t) && preferences.putUInt("fails", 0) == sizeof(uint32_t);
    preferences.end();
    return ok;
}

void clearConsolePassword() {
    Preferences preferences;
    if (!preferences.begin(kNamespace, false)) return;
    preferences.clear();
    preferences.end();
}

void saveConsoleFailures(uint32_t failures) {
    Preferences preferences;
    if (!preferences.begin(kNamespace, false)) return;
    preferences.putUInt("fails", failures);
    preferences.end();
}

void useExternalMemoryForTls() {
    if (psramFound()) mbedtls_platform_set_calloc_free(tlsCalloc, heap_caps_free);
}

bool describeCaCert(const std::string& pem, std::string& summary) {
    mbedtls_x509_crt certificate;
    mbedtls_x509_crt_init(&certificate);
    // The PEM parser needs the terminating NUL in the length.
    if (mbedtls_x509_crt_parse(&certificate, reinterpret_cast<const unsigned char*>(pem.c_str()), pem.size() + 1) != 0) {
        mbedtls_x509_crt_free(&certificate);
        return false;
    }
    char subject[96];
    if (mbedtls_x509_dn_gets(subject, sizeof subject, &certificate.subject) < 0) subject[0] = '\0';
    unsigned char digest[32];
    mbedtls_sha256(certificate.raw.p, certificate.raw.len, digest, 0);
    char fingerprint[3 * 8];
    snprintf(fingerprint, sizeof fingerprint, "%02X:%02X:%02X:%02X:%02X:%02X:%02X", digest[0], digest[1], digest[2], digest[3],
             digest[4], digest[5], digest[6]);
    char text[200];
    snprintf(text, sizeof text, "%s, vence %04d-%02d-%02d, SHA-256 %s...", subject, certificate.valid_to.year, certificate.valid_to.mon,
             certificate.valid_to.day, fingerprint);
    summary = text;
    mbedtls_x509_crt_free(&certificate);
    return true;
}

std::string describeTlsError(int code, const std::string& host) {
    switch (code) {
        case 0:
            return "sin respuesta de la central";
        case -1:
            return "no se pudo abrir la conexión con " + host;
        case MBEDTLS_ERR_X509_CERT_VERIFY_FAILED:
            return "TLS: el certificado de la central no es de la autoridad configurada (connection.ca_cert) o no es para " + host;
        case MBEDTLS_ERR_X509_INVALID_FORMAT:
        case MBEDTLS_ERR_PEM_NO_HEADER_FOOTER_PRESENT:
            return "TLS: connection.ca_cert no es un certificado válido";
        case MBEDTLS_ERR_SSL_TIMEOUT:
            return "TLS: la central no completó el cifrado a tiempo";
        default:
            break;
    }
    char text[96];
    mbedtls_strerror(code, text, sizeof text);
    return std::string("TLS: ") + text;
}

}  // namespace device
