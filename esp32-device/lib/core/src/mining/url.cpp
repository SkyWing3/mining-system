#include "mining/url.h"

#include <cstdlib>

namespace mining {

namespace {
constexpr const char* kSocketSuffix = "/ws/device";

bool endsWith(const std::string& value, const std::string& suffix) {
    return value.size() >= suffix.size() && value.compare(value.size() - suffix.size(), suffix.size(), suffix) == 0;
}
}  // namespace

std::string CentralUrl::voicePath() const {
    std::string base = endsWith(path, kSocketSuffix) ? path.substr(0, path.size() - std::string(kSocketSuffix).size()) : "";
    return base + "/api/device/voice";
}

bool parseCentralUrl(const std::string& url, CentralUrl& out, std::string& error) {
    const char* kInvalid = "connection.url debe ser una dirección wss:// (o ws://) sin credenciales.";
    bool secure;
    std::string rest;
    if (url.compare(0, 6, "wss://") == 0) {
        secure = true;
        rest = url.substr(6);
    } else if (url.compare(0, 5, "ws://") == 0) {
        secure = false;
        rest = url.substr(5);
    } else {
        error = kInvalid;
        return false;
    }
    size_t slash = rest.find('/');
    std::string authority = rest.substr(0, slash);
    std::string path = slash == std::string::npos ? "/" : rest.substr(slash);
    size_t cut = path.find_first_of("?#");
    if (cut != std::string::npos) path = path.substr(0, cut);
    if (path.empty()) path = "/";

    if (authority.empty() || authority.find('@') != std::string::npos || authority.find('[') != std::string::npos ||
        authority.find_first_of(" \t") != std::string::npos) {
        error = kInvalid;
        return false;
    }
    std::string host = authority;
    long port = secure ? 443 : 80;
    size_t colon = authority.rfind(':');
    if (colon != std::string::npos) {
        host = authority.substr(0, colon);
        std::string digits = authority.substr(colon + 1);
        char* end = nullptr;
        port = digits.empty() ? 0 : std::strtol(digits.c_str(), &end, 10);
        if (digits.empty() || *end != '\0' || port < 1 || port > 65535) {
            error = "connection.url: puerto inválido.";
            return false;
        }
    }
    if (host.empty()) {
        error = "connection.url debe incluir el host de la central.";
        return false;
    }
    out.host = host;
    out.port = static_cast<uint16_t>(port);
    out.path = path;
    out.secure = secure;
    return true;
}

}  // namespace mining
