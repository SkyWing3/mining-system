// Dirección de la central: wss://host[:puerto]/ruta (o ws:// sin cifrar).
#pragma once

#include <cstdint>
#include <string>

namespace mining {

struct CentralUrl {
    std::string host;
    uint16_t port = 443;
    // Ruta del WebSocket, por ejemplo /ws/device.
    std::string path = "/";
    // wss:// (TLS); la subida de voz usa entonces https://.
    bool secure = true;

    // Ruta HTTP de la subida de voz en el mismo host (como ConnectionConfig.voice_url en Python).
    std::string voicePath() const;
};

// Admite wss:// y ws://; rechaza credenciales en la URL. Si ws:// se permite lo decide la configuración.
bool parseCentralUrl(const std::string& url, CentralUrl& out, std::string& error);

}  // namespace mining
