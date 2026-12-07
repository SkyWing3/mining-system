#include "serial_io.h"

#include <Arduino.h>

#include <algorithm>
#include <atomic>
#include <cstdarg>
#include <cstdio>

namespace device {

void beginSerial() {
    Serial.setRxBufferSize(4096);
    Serial.begin(115200);
    USBSerial.setRxBufferSize(4096);
    USBSerial.setTxBufferSize(2048);
    // Without a host reading, the USB port drops output instead of stalling the tasks.
    USBSerial.setTxTimeoutMs(0);
    USBSerial.begin();
}

namespace {
// Set when the host stopped reading: output is dropped at once until it drains the buffer again.
std::atomic<bool> usbStalled{false};

// Long replies (config with the CA certificate) are larger than the USB buffer: with a host
// reading, wait briefly for it to drain; without one, drop the text as before. Only one wait per
// stall, so a PC with no terminal open never slows the tasks that log.
void writeUsb(const char* text, size_t length) {
    if (usbStalled && USBSerial.availableForWrite() <= 0) return;
    usbStalled = false;
    uint32_t deadline = millis() + 300;
    while (length > 0 && HWCDC::isConnected()) {
        int room = USBSerial.availableForWrite();
        if (room <= 0) {
            if (static_cast<int32_t>(millis() - deadline) > 0) {
                usbStalled = true;
                return;
            }
            delay(1);
            continue;
        }
        size_t written = USBSerial.write(reinterpret_cast<const uint8_t*>(text), std::min(static_cast<size_t>(room), length));
        text += written;
        length -= written;
        deadline = millis() + 300;
    }
}
}  // namespace

void serialWrite(const char* text) {
    Serial.print(text);
    writeUsb(text, strlen(text));
}

void serialPrintf(const char* format, ...) {
    char buffer[384];
    va_list args;
    va_start(args, format);
    vsnprintf(buffer, sizeof buffer, format, args);
    va_end(args);
    serialWrite(buffer);
}

Stream& consoleStream(size_t index) {
    if (index == 0) return Serial;
    return USBSerial;
}

}  // namespace device
