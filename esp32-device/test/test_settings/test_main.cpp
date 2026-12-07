// Configuración JSON (equivalente a la parte de configuración de tests/test_interface.py).
#include <unity.h>

#include "mining/settings.h"
#include "mining/url.h"

using namespace mining;

void setUp() {}
void tearDown() {}

// Any PEM-shaped text passes the settings check; the board parses it with mbedTLS.
static const std::string kCa = "-----BEGIN CERTIFICATE-----\\nMIIB\\n-----END CERTIFICATE-----\\n";
static const std::string kKey(64, 'a');

static std::string patched(const std::string& patch) {
    std::string merged, error;
    TEST_ASSERT_TRUE_MESSAGE(mergeSettingsJson(defaultSettingsJson(), patch, merged, error), error.c_str());
    return merged;
}

static void expectInvalid(const std::string& patch, const char* fragment) {
    Settings settings;
    std::string error;
    TEST_ASSERT_FALSE_MESSAGE(parseSettings(patched(patch), settings, error), patch.c_str());
    TEST_ASSERT_TRUE_MESSAGE(error.find(fragment) != std::string::npos, error.c_str());
}

void test_default_config_loads() {
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(std::string(defaultSettingsJson()), settings, error), error.c_str());
    TEST_ASSERT_EQUAL(0x3C, settings.display.address);
    TEST_ASSERT_EQUAL(0x5A, settings.sensors.mlx90614.address);
    TEST_ASSERT_EQUAL(4, settings.sensors.co.pin);
    TEST_ASSERT_FALSE(settings.sensors.co.calibration.has_value());
    TEST_ASSERT_TRUE(settings.connection.has_value());
    // Without a credential the link is not configured, as in the Python version.
    TEST_ASSERT_FALSE(settings.linkConfigured());
    TEST_ASSERT_FALSE(settings.alerts.buzzerActiveHigh);
    TEST_ASSERT_EQUAL(48, settings.alerts.ledPin);
    TEST_ASSERT_EQUAL(64, settings.alerts.ledBrightness);
    TEST_ASSERT_EQUAL(16000, settings.voice.sampleRate);
}

void test_minimal_config_uses_defaults() {
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(std::string("{}"), settings, error), error.c_str());
    TEST_ASSERT_FALSE(settings.connection.has_value());
    TEST_ASSERT_EQUAL(5, settings.buttons.up);
    TEST_ASSERT_EQUAL(35, static_cast<int>(settings.alerts.coPpm.caution));
}

void test_configured_link_requires_wifi() {
    expectInvalid("{\"connection\":{\"api_key\":\"" + kKey + "\",\"ca_cert\":\"" + kCa + "\"}}", "wifi.networks");
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(patched("{\"wifi\":{\"ssid\":\"Mina\",\"password\":\"segura123\"},"
                                                   "\"connection\":{\"api_key\":\"" + kKey + "\",\"ca_cert\":\"" + kCa + "\"}}"),
                                           settings, error),
                             error.c_str());
    TEST_ASSERT_TRUE(settings.linkConfigured());
    TEST_ASSERT_EQUAL(1u, settings.wifi.networks.size());
}

void test_several_wifi_networks() {
    Settings settings;
    std::string error;
    // A protected network and an open one (empty or missing password).
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(patched("{\"wifi\":{\"networks\":[{\"ssid\":\"Casa\",\"password\":\"segura123\"},"
                                                   "{\"ssid\":\"Campus\"}]}}"),
                                           settings, error),
                             error.c_str());
    TEST_ASSERT_EQUAL(2u, settings.wifi.networks.size());
    TEST_ASSERT_EQUAL_STRING("Casa", settings.wifi.networks[0].ssid.c_str());
    TEST_ASSERT_EQUAL_STRING("segura123", settings.wifi.networks[0].password.c_str());
    TEST_ASSERT_TRUE(settings.wifi.networks[1].password.empty());
    // wifi.ssid is added to the list.
    TEST_ASSERT_TRUE(parseSettings(patched("{\"wifi\":{\"ssid\":\"Mina\",\"networks\":[{\"ssid\":\"Campus\"}]}}"), settings, error));
    TEST_ASSERT_EQUAL(2u, settings.wifi.networks.size());
    expectInvalid("{\"wifi\":{\"networks\":[{\"ssid\":\"A\"},{\"ssid\":\"A\"}]}}", "repetida");
    expectInvalid("{\"wifi\":{\"networks\":[{\"password\":\"segura123\"}]}}", "wifi.networks[0].ssid");
    expectInvalid("{\"wifi\":{\"networks\":[{\"ssid\":\"A\",\"password\":\"corta\"}]}}", "8 caracteres");
    expectInvalid("{\"wifi\":{\"networks\":{\"ssid\":\"A\"}}}", "lista");
    expectInvalid("{\"wifi\":{\"networks\":[\"A\"]}}", "objeto");
}

void test_duplicate_and_reserved_pins_rejected() {
    expectInvalid("{\"buttons\":{\"up\":6}}", "ya está en uso");
    expectInvalid("{\"alerts\":{\"buzzer\":{\"pin\":8}}}", "ya está en uso");
    // The LED is the on-board one: only its two possible GPIO are accepted.
    expectInvalid("{\"alerts\":{\"led\":{\"pin\":15}}}", "led.pin");
    expectInvalid("{\"alerts\":{\"led\":{\"brightness\":0}}}", "led.brightness");
    expectInvalid("{\"buttons\":{\"up\":48}}", "no disponible");
    expectInvalid("{\"buttons\":{\"enter\":19}}", "no disponible");
    expectInvalid("{\"alerts\":{\"buzzer\":{\"pin\":0}}}", "no disponible");
    expectInvalid("{\"voice\":{\"pins\":{\"sd\":35}}}", "no disponible");
    // ADC2 pins do not work with Wi-Fi.
    expectInvalid("{\"sensors\":{\"co\":{\"pin\":11}}}", "ADC1");
    // Disabled features free their pins.
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(patched("{\"voice\":{\"enabled\":false},\"buttons\":{\"up\":12}}"), settings, error),
                             error.c_str());
    // DevKitC-1 v1.1 has the on-board LED on GPIO 38.
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(patched("{\"alerts\":{\"led\":{\"pin\":38}}}"), settings, error), error.c_str());
    TEST_ASSERT_EQUAL(38, settings.alerts.ledPin);
}

void test_invalid_values_rejected() {
    expectInvalid("{\"connection\":{\"api_key\":\"abc\"}}", "api_key");
    expectInvalid("{\"connection\":{\"heartbeat_seconds\":2}}", "heartbeat_seconds");
    expectInvalid("{\"connection\":{\"url\":\"ws://user:pw@mina/ws/device\"}}", "sin credenciales");
    expectInvalid("{\"alerts\":{\"thresholds\":{\"co_ppm\":{\"caution\":200,\"danger\":35}}}}", "caution");
    expectInvalid("{\"display\":{\"rotate\":1}}", "Rotación");
    expectInvalid("{\"display\":{\"address\":\"0x99\"}}", "dirección I2C");
    expectInvalid("{\"voice\":{\"sample_rate\":48000}}", "2 MB");
    expectInvalid("{\"voice\":{\"sample_rate\":12000}}", "sample_rate");
    expectInvalid("{\"voice\":{\"slot\":\"both\"}}", "voice.slot");
    expectInvalid("{\"sensors\":{\"co\":{\"samples\":1.5}}}", "co.samples");
    expectInvalid("{\"sensors\":{\"co\":{\"calibration\":{\"baseline_volts\":4,\"ppm_per_volt\":100}}}}", "3,3 V");
    expectInvalid("{\"alerts\":{\"enabled\":\"si\"}}", "true o false");
    expectInvalid("{\"i2c\":{\"frequency\":400000}}", "100000");
    expectInvalid("{\"wifi\":{\"password\":\"corta\"}}", "8 caracteres");
    Settings settings;
    std::string error;
    TEST_ASSERT_FALSE(parseSettings(std::string("[1,2]"), settings, error));
    TEST_ASSERT_FALSE(parseSettings(std::string("{"), settings, error));
}

void test_merge_keeps_other_keys_and_null_clears() {
    std::string merged = patched("{\"sensors\":{\"co\":{\"calibration\":{\"baseline_volts\":0.41,\"ppm_per_volt\":250}}}}");
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(merged, settings, error), error.c_str());
    TEST_ASSERT_TRUE(settings.sensors.co.calibration.has_value());
    TEST_ASSERT_DOUBLE_WITHIN(1e-6, 0.41, settings.sensors.co.calibration->baselineVolts);
    TEST_ASSERT_EQUAL(180, settings.sensors.co.warmupSeconds);
    TEST_ASSERT_TRUE(settings.sensors.mlx90614.enabled);
    std::string cleared;
    TEST_ASSERT_TRUE(mergeSettingsJson(merged, "{\"sensors\":{\"co\":{\"calibration\":null}}}", cleared, error));
    TEST_ASSERT_TRUE(parseSettings(cleared, settings, error));
    TEST_ASSERT_FALSE(settings.sensors.co.calibration.has_value());
}

void test_masked_secrets_are_hidden_and_never_written_back() {
    std::string withSecret = patched("{\"wifi\":{\"ssid\":\"Mina\",\"password\":\"secreta123\"}}");
    std::string shown = maskedSettingsJson(withSecret);
    TEST_ASSERT_TRUE(shown.find("secreta123") == std::string::npos);
    TEST_ASSERT_TRUE(shown.find(kMaskedSecret) != std::string::npos);
    // Pasting the masked document back keeps the real password.
    std::string merged, error;
    TEST_ASSERT_TRUE(mergeSettingsJson(withSecret, shown, merged, error));
    TEST_ASSERT_TRUE(merged.find("secreta123") != std::string::npos);
    // An empty password stays visible as empty.
    TEST_ASSERT_TRUE(maskedSettingsJson(defaultSettingsJson()).find(kMaskedSecret) == std::string::npos);

    // Network list: the masked password is replaced by the stored one of the same SSID.
    std::string networks =
        patched("{\"wifi\":{\"networks\":[{\"ssid\":\"Casa\",\"password\":\"secreta123\"},{\"ssid\":\"Campus\",\"password\":\"\"}]}}");
    shown = maskedSettingsJson(networks);
    TEST_ASSERT_TRUE(shown.find("secreta123") == std::string::npos);
    TEST_ASSERT_TRUE(mergeSettingsJson(networks, shown, merged, error));
    Settings settings;
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(merged, settings, error), error.c_str());
    TEST_ASSERT_EQUAL_STRING("secreta123", settings.wifi.networks[0].password.c_str());
    TEST_ASSERT_TRUE(settings.wifi.networks[1].password.empty());
    // A masked password for a network that was never stored cannot be recovered.
    TEST_ASSERT_FALSE(mergeSettingsJson(networks, "{\"wifi\":{\"networks\":[{\"ssid\":\"Otra\",\"password\":\"********\"}]}}", merged, error));
    TEST_ASSERT_TRUE(error.find("Otra") != std::string::npos);
}

void test_central_url() {
    CentralUrl url;
    std::string error;
    TEST_ASSERT_TRUE(parseCentralUrl("wss://franco-rasp4.local/ws/device", url, error));
    TEST_ASSERT_TRUE(url.secure);
    TEST_ASSERT_EQUAL(443, url.port);
    TEST_ASSERT_TRUE(parseCentralUrl("ws://franco-rasp4.local/ws/device", url, error));
    TEST_ASSERT_FALSE(url.secure);
    TEST_ASSERT_EQUAL_STRING("franco-rasp4.local", url.host.c_str());
    TEST_ASSERT_EQUAL(80, url.port);
    TEST_ASSERT_EQUAL_STRING("/ws/device", url.path.c_str());
    TEST_ASSERT_EQUAL_STRING("/api/device/voice", url.voicePath().c_str());
    TEST_ASSERT_TRUE(parseCentralUrl("ws://192.168.1.20:5080/mina/ws/device?x=1", url, error));
    TEST_ASSERT_EQUAL(5080, url.port);
    TEST_ASSERT_EQUAL_STRING("/mina/api/device/voice", url.voicePath().c_str());
    TEST_ASSERT_TRUE(parseCentralUrl("wss://192.168.1.20:8443/ws/device", url, error));
    TEST_ASSERT_TRUE(url.secure);
    TEST_ASSERT_EQUAL(8443, url.port);
    TEST_ASSERT_FALSE(parseCentralUrl("http://mina/ws/device", url, error));
    TEST_ASSERT_FALSE(parseCentralUrl("https://mina/ws/device", url, error));
    TEST_ASSERT_FALSE(parseCentralUrl("wss://user:pw@mina/ws/device", url, error));
    TEST_ASSERT_FALSE(parseCentralUrl("ws://mina:99999/ws/device", url, error));
    TEST_ASSERT_FALSE(parseCentralUrl("ws:///ws/device", url, error));
}

void test_encrypted_link_by_default() {
    Settings settings;
    std::string error;
    TEST_ASSERT_TRUE(parseSettings(std::string(defaultSettingsJson()), settings, error));
    TEST_ASSERT_EQUAL_STRING("wss://franco-rasp4.local/ws/device", settings.connection->url.c_str());
    TEST_ASSERT_FALSE(settings.connection->allowInsecure);
    // Plain ws:// needs an explicit opt-in.
    expectInvalid("{\"connection\":{\"url\":\"ws://mina/ws/device\"}}", "allow_insecure");
    TEST_ASSERT_TRUE_MESSAGE(
        parseSettings(patched("{\"connection\":{\"url\":\"ws://mina/ws/device\",\"allow_insecure\":true}}"), settings, error),
        error.c_str());
    TEST_ASSERT_TRUE(settings.connection->allowInsecure);
    // The credential is only sent to a central verified with its CA.
    expectInvalid("{\"wifi\":{\"ssid\":\"Mina\"},\"connection\":{\"api_key\":\"" + kKey + "\"}}", "ca_cert");
    expectInvalid("{\"connection\":{\"ca_cert\":\"no es un certificado\"}}", "PEM");
    expectInvalid("{\"connection\":{\"ca_cert\":\"" + std::string(kMaxCaCertBytes + 1, 'x') + "\"}}", "demasiado largo");
    expectInvalid("{\"connection\":{\"allow_insecure\":\"si\"}}", "true o false");
    TEST_ASSERT_TRUE_MESSAGE(parseSettings(patched("{\"wifi\":{\"ssid\":\"Mina\"},\"connection\":{\"api_key\":\"" + kKey +
                                                   "\",\"ca_cert\":\"" + kCa + "\"}}"),
                                           settings, error),
                             error.c_str());
    TEST_ASSERT_TRUE(settings.connection->caCert.find("BEGIN CERTIFICATE") != std::string::npos);
}

void test_changing_the_central_needs_the_credential_again() {
    std::string stored = patched("{\"wifi\":{\"ssid\":\"Mina\"},\"connection\":{\"api_key\":\"" + kKey + "\",\"ca_cert\":\"" + kCa + "\"}}");
    std::string merged, error;
    // Redirecting the bracelet, or relaxing its checks, without the credential is refused...
    TEST_ASSERT_FALSE(mergeSettingsJson(stored, "{\"connection\":{\"url\":\"wss://otra.example/ws/device\"}}", merged, error));
    TEST_ASSERT_TRUE_MESSAGE(error.find("connection.url") != std::string::npos && error.find("api_key") != std::string::npos,
                             error.c_str());
    TEST_ASSERT_FALSE(mergeSettingsJson(stored, "{\"connection\":{\"ca_cert\":\"" + kCa + "x\"}}", merged, error));
    TEST_ASSERT_FALSE(mergeSettingsJson(stored, "{\"connection\":{\"allow_insecure\":true}}", merged, error));
    // ...also when the masked credential from `config` is pasted back.
    TEST_ASSERT_FALSE(mergeSettingsJson(
        stored, "{\"connection\":{\"url\":\"wss://otra.example/ws/device\",\"api_key\":\"********\"}}", merged, error));
    // With the credential in the same change it is accepted.
    TEST_ASSERT_TRUE_MESSAGE(
        mergeSettingsJson(stored, "{\"connection\":{\"url\":\"wss://otra.example/ws/device\",\"api_key\":\"" + kKey + "\"}}",
                          merged, error),
        error.c_str());
    // Unchanged values and other settings need nothing more.
    TEST_ASSERT_TRUE_MESSAGE(mergeSettingsJson(stored, maskedSettingsJson(stored), merged, error), error.c_str());
    TEST_ASSERT_TRUE(mergeSettingsJson(stored, "{\"connection\":{\"heartbeat_seconds\":10}}", merged, error));
    // Without a stored credential there is nothing to protect.
    TEST_ASSERT_TRUE(mergeSettingsJson(defaultSettingsJson(), "{\"connection\":{\"url\":\"wss://otra.example/ws/device\"}}", merged,
                                       error));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_default_config_loads);
    RUN_TEST(test_minimal_config_uses_defaults);
    RUN_TEST(test_configured_link_requires_wifi);
    RUN_TEST(test_several_wifi_networks);
    RUN_TEST(test_duplicate_and_reserved_pins_rejected);
    RUN_TEST(test_invalid_values_rejected);
    RUN_TEST(test_merge_keeps_other_keys_and_null_clears);
    RUN_TEST(test_masked_secrets_are_hidden_and_never_written_back);
    RUN_TEST(test_central_url);
    RUN_TEST(test_encrypted_link_by_default);
    RUN_TEST(test_changing_the_central_needs_the_credential_again);
    return UNITY_END();
}
