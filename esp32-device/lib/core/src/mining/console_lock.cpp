#include "mining/console_lock.h"

#include <algorithm>
#include <utility>

namespace mining {

namespace {
constexpr uint32_t kFreeAttempts = 3;
constexpr Millis kFirstLockoutMs = 30 * 1000;
constexpr Millis kMaxLockoutMs = 15 * 60 * 1000;
}  // namespace

std::string consolePasswordProblem(const std::string& password) {
    if (password.size() < kMinConsolePassword || password.size() > kMaxConsolePassword)
        return "La contraseña de la consola debe tener entre " + std::to_string(kMinConsolePassword) + " y " +
               std::to_string(kMaxConsolePassword) + " caracteres.";
    return "";
}

Millis consoleLockoutMs(uint32_t failures) {
    if (failures < kFreeAttempts) return 0;
    Millis wait = kFirstLockoutMs;
    for (uint32_t extra = failures - kFreeAttempts; extra > 0 && wait < kMaxLockoutMs; --extra) wait *= 2;
    return std::min(wait, kMaxLockoutMs);
}

bool sameSecret(const std::string& a, const std::string& b) {
    if (a.size() != b.size()) return false;
    unsigned char difference = 0;
    for (size_t i = 0; i < a.size(); ++i) difference |= static_cast<unsigned char>(a[i] ^ b[i]);
    return difference == 0;
}

ConsoleLock::ConsoleLock(PasswordHasher& hasher, MonotonicClock clock, SaveFailures saveFailures, uint32_t iterations)
    : hasher_(hasher), clock_(std::move(clock)), saveFailures_(std::move(saveFailures)), iterations_(iterations) {}

void ConsoleLock::load(std::optional<PasswordRecord> record, uint32_t failures) {
    record_ = std::move(record);
    failures_ = record_ ? failures : 0;
    open_ = !record_;
    // Without a wall clock the wait restarts at boot, so rebooting never shortens it.
    blockedUntil_ = clock_() + consoleLockoutMs(failures_);
}

bool ConsoleLock::unlocked() {
    if (!record_) return true;
    if (open_ && clock_() - lastUse_ >= kConsoleIdleLockMs) open_ = false;
    return open_;
}

void ConsoleLock::touch() { lastUse_ = clock_(); }

ConsoleLock::Result ConsoleLock::unlock(const std::string& password, Millis& waitMs) {
    waitMs = 0;
    if (!record_) return Result::NoPassword;
    Millis now = clock_();
    if (now < blockedUntil_) {
        waitMs = blockedUntil_ - now;
        return Result::Wait;
    }
    // Counted before checking, so cutting the power during the check does not skip it.
    saveFailures_(failures_ + 1);
    std::string derived = hasher_.derive(password, record_->salt, record_->iterations);
    if (!sameSecret(derived, record_->hash)) {
        ++failures_;
        blockedUntil_ = clock_() + consoleLockoutMs(failures_);
        waitMs = blockedUntil_ - clock_();
        return Result::Wrong;
    }
    failures_ = 0;
    saveFailures_(0);
    open_ = true;
    lastUse_ = clock_();
    return Result::Unlocked;
}

bool ConsoleLock::setPassword(const std::string& password, PasswordRecord& out, std::string& error) {
    if (!unlocked()) {
        error = "La consola está bloqueada: primero unlock <contraseña>.";
        return false;
    }
    error = consolePasswordProblem(password);
    if (!error.empty()) return false;
    PasswordRecord record;
    record.salt = hasher_.randomSalt();
    record.iterations = iterations_;
    record.hash = hasher_.derive(password, record.salt, record.iterations);
    record_ = record;
    failures_ = 0;
    open_ = true;
    lastUse_ = clock_();
    out = record;
    return true;
}

void ConsoleLock::clearPassword() {
    record_.reset();
    failures_ = 0;
    open_ = true;
}

}  // namespace mining
