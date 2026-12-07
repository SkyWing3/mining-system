// Contraseña de la consola serie: bloqueo, esperas tras errores e inactividad.
#include <unity.h>

#include <vector>

#include "mining/console_lock.h"

using namespace mining;

void setUp() {}
void tearDown() {}

namespace {

// Deterministic stand-in for PBKDF2: still depends on the password, salt and iterations.
class FakeHasher : public PasswordHasher {
public:
    int derivations = 0;
    std::string derive(const std::string& password, const std::string& salt, uint32_t iterations) override {
        ++derivations;
        return "h(" + password + "|" + salt + "|" + std::to_string(iterations) + ")";
    }
    std::string randomSalt() override { return "sal" + std::to_string(++salts); }

private:
    int salts = 0;
};

struct Harness {
    FakeHasher hasher;
    Millis now = 1000;
    std::vector<uint32_t> saved;
    ConsoleLock lock{hasher, [this] { return now; }, [this](uint32_t failures) { saved.push_back(failures); }, 1000};

    PasswordRecord withPassword(const std::string& password) {
        PasswordRecord record;
        std::string error;
        TEST_ASSERT_TRUE_MESSAGE(lock.setPassword(password, record, error), error.c_str());
        return record;
    }
};

}  // namespace

void test_without_password_the_console_is_open() {
    Harness h;
    h.lock.load(std::nullopt, 7);
    TEST_ASSERT_FALSE(h.lock.hasPassword());
    TEST_ASSERT_TRUE(h.lock.unlocked());
    h.now += kConsoleIdleLockMs * 2;
    TEST_ASSERT_TRUE(h.lock.unlocked());
    Millis wait;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::NoPassword), static_cast<int>(h.lock.unlock("x", wait)));
}

void test_stored_password_starts_locked_and_unlocks() {
    Harness h;
    PasswordRecord record = h.withPassword("galeria-norte-7");
    TEST_ASSERT_EQUAL_STRING("sal1", record.salt.c_str());
    TEST_ASSERT_EQUAL(1000u, record.iterations);
    // The password itself is never stored.
    TEST_ASSERT_TRUE(record.hash.find("galeria-norte-7") != std::string::npos);  // fake hash shows its input...
    TEST_ASSERT_TRUE(record.hash != "galeria-norte-7");                        // ...but it is not the password
    h.lock.load(record, 0);
    TEST_ASSERT_FALSE(h.lock.unlocked());
    Millis wait;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Unlocked), static_cast<int>(h.lock.unlock("galeria-norte-7", wait)));
    TEST_ASSERT_TRUE(h.lock.unlocked());
    h.lock.lock();
    TEST_ASSERT_FALSE(h.lock.unlocked());
}

void test_wrong_passwords_impose_growing_waits_that_survive_a_reboot() {
    Harness h;
    PasswordRecord record = h.withPassword("galeria-norte-7");
    h.lock.load(record, 0);
    Millis wait;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wrong), static_cast<int>(h.lock.unlock("intento-1", wait)));
    TEST_ASSERT_EQUAL(0, wait);
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wrong), static_cast<int>(h.lock.unlock("intento-2", wait)));
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wrong), static_cast<int>(h.lock.unlock("intento-3", wait)));
    TEST_ASSERT_EQUAL(30000, wait);
    // The failure is stored before each check.
    TEST_ASSERT_EQUAL(3u, h.saved.back());
    // While waiting, even the right password is not checked.
    int derivations = h.hasher.derivations;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wait), static_cast<int>(h.lock.unlock("galeria-norte-7", wait)));
    TEST_ASSERT_EQUAL(derivations, h.hasher.derivations);
    TEST_ASSERT_EQUAL(30000, wait);
    h.now += 30000;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wrong), static_cast<int>(h.lock.unlock("intento-4", wait)));
    TEST_ASSERT_EQUAL(60000, wait);
    // Rebooting keeps the count and restarts the wait.
    Harness rebooted;
    rebooted.lock.load(record, 4);
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Wait), static_cast<int>(rebooted.lock.unlock("galeria-norte-7", wait)));
    TEST_ASSERT_EQUAL(60000, wait);
    rebooted.now += 60000;
    TEST_ASSERT_EQUAL(static_cast<int>(ConsoleLock::Result::Unlocked),
                      static_cast<int>(rebooted.lock.unlock("galeria-norte-7", wait)));
    TEST_ASSERT_EQUAL(0u, rebooted.lock.failures());
    TEST_ASSERT_EQUAL(0u, rebooted.saved.back());
}

void test_lockout_schedule_is_capped() {
    TEST_ASSERT_EQUAL(0, consoleLockoutMs(0));
    TEST_ASSERT_EQUAL(0, consoleLockoutMs(2));
    TEST_ASSERT_EQUAL(30000, consoleLockoutMs(3));
    TEST_ASSERT_EQUAL(120000, consoleLockoutMs(5));
    TEST_ASSERT_EQUAL(15 * 60 * 1000, consoleLockoutMs(9));
    TEST_ASSERT_EQUAL(15 * 60 * 1000, consoleLockoutMs(4000000000u));
}

void test_idle_console_locks_again() {
    Harness h;
    PasswordRecord record = h.withPassword("galeria-norte-7");
    h.lock.load(record, 0);
    Millis wait;
    h.lock.unlock("galeria-norte-7", wait);
    h.now += kConsoleIdleLockMs - 1;
    TEST_ASSERT_TRUE(h.lock.unlocked());
    h.lock.touch();
    h.now += kConsoleIdleLockMs - 1;
    TEST_ASSERT_TRUE(h.lock.unlocked());
    h.now += 1;
    TEST_ASSERT_FALSE(h.lock.unlocked());
}

void test_new_passwords_are_checked_and_need_an_open_console() {
    Harness h;
    PasswordRecord record;
    std::string error;
    TEST_ASSERT_FALSE(h.lock.setPassword("corta", record, error));
    TEST_ASSERT_TRUE(error.find("entre 8 y 64") != std::string::npos);
    TEST_ASSERT_FALSE(h.lock.setPassword(std::string(65, 'x'), record, error));
    record = h.withPassword("galeria-norte-7");
    h.lock.lock();
    TEST_ASSERT_FALSE(h.lock.setPassword("otra-clave-123", record, error));
    TEST_ASSERT_TRUE(error.find("bloqueada") != std::string::npos);
    h.lock.clearPassword();
    TEST_ASSERT_TRUE(h.lock.unlocked());
    TEST_ASSERT_FALSE(h.lock.hasPassword());
}

void test_secret_comparison() {
    TEST_ASSERT_TRUE(sameSecret("abc", "abc"));
    TEST_ASSERT_FALSE(sameSecret("abc", "abd"));
    TEST_ASSERT_FALSE(sameSecret("abc", "abcd"));
    TEST_ASSERT_FALSE(sameSecret("", "a"));
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_without_password_the_console_is_open);
    RUN_TEST(test_stored_password_starts_locked_and_unlocks);
    RUN_TEST(test_wrong_passwords_impose_growing_waits_that_survive_a_reboot);
    RUN_TEST(test_lockout_schedule_is_capped);
    RUN_TEST(test_idle_console_locks_again);
    RUN_TEST(test_new_passwords_are_checked_and_need_an_open_console);
    RUN_TEST(test_secret_comparison);
    return UNITY_END();
}
