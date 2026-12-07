#!/usr/bin/env python3
"""Envía una configuración JSON a la manilla por la consola serie.

Solo se envían las claves presentes en el archivo: la manilla las combina con
su configuración actual, la valida, la guarda en la flash y se reinicia.

Usar el Python de PlatformIO, que ya incluye pyserial:

    ~/.platformio/penv/bin/python tools/configure.py --port /dev/cu.usbserial-0001 config/settings.json

Para enlazar la manilla con la central por wss:// se agregan el certificado de la
autoridad de la central y la credencial, que se escribe sin que quede en pantalla
ni en el historial:

    ~/.platformio/penv/bin/python tools/configure.py --port /dev/cu.usbmodem1101 \
        --ca ../secrets/tls/ca.crt --ask-api-key config/settings.json

Si la consola tiene contraseña, --unlock la pide antes de enviar el cambio.
Con `pio device list` se ven los puertos disponibles.
"""
from __future__ import annotations

import argparse
import getpass
import json
import re
import sys
import time

try:
    import serial
except ImportError:  # pragma: no cover - depends on the environment
    sys.exit("Falta pyserial: ejecuta este script con ~/.platformio/penv/bin/python")

READY = "Consola de la manilla lista"
SAVED = "Configuración guardada"
LOCKED = "Consola bloqueada"
UNLOCKED = "Consola desbloqueada"
KEY = re.compile(r"[0-9a-fA-F]{64}")


def read_reply(port: serial.Serial, seconds: float, *endings: str) -> str | None:
    """Returns the first line containing one of the endings, an error line, or None on timeout."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        text = port.readline().decode("utf-8", "replace").rstrip()
        if text.startswith("Error:") or any(ending in text for ending in endings):
            return text
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Configurar la manilla ESP32 por la consola serie")
    parser.add_argument("--port", required=True, help="Puerto serie de la placa (conector UART/COM)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--ca", metavar="ca.crt", help="Certificado PEM de la autoridad de la central (secrets/tls/ca.crt)")
    parser.add_argument("--ask-api-key", action="store_true", help="Pide la credencial de la central sin mostrarla")
    parser.add_argument("--unlock", action="store_true", help="Pide la contraseña de la consola antes de enviar el cambio")
    parser.add_argument("file", nargs="?", help="JSON con las claves a cambiar, por ejemplo config/settings.json")
    args = parser.parse_args()

    data = {}
    if args.file:
        with open(args.file, encoding="utf-8") as source:
            data = json.load(source)
        if not isinstance(data, dict):
            print("El archivo debe contener un objeto JSON.", file=sys.stderr)
            return 1
    connection = data.setdefault("connection", {}) if args.ca or args.ask_api_key else None
    if args.ca:
        with open(args.ca, encoding="ascii") as source:
            pem = source.read().strip() + "\n"
        if "-----BEGIN CERTIFICATE-----" not in pem:
            print(f"{args.ca} no es un certificado PEM.", file=sys.stderr)
            return 1
        connection["ca_cert"] = pem
    if args.ask_api_key:
        key = getpass.getpass("Credencial de la central (64 caracteres): ").strip()
        if not KEY.fullmatch(key):
            print("La credencial debe tener 64 caracteres hexadecimales.", file=sys.stderr)
            return 1
        connection["api_key"] = key
    if not data:
        print("Nada que enviar: indica un archivo JSON, --ca o --ask-api-key.", file=sys.stderr)
        return 1
    password = getpass.getpass("Contraseña de la consola: ") if args.unlock else None
    line = "config set " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"

    port = serial.Serial()
    port.port, port.baudrate, port.timeout = args.port, args.baud, 0.2
    # Keep DTR/RTS released so opening the port does not reset the board.
    port.dtr = False
    port.rts = False
    port.open()
    with port:
        # If the board did reset anyway, wait for the console to come up.
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if READY in port.readline().decode("utf-8", "replace"):
                break
        port.reset_input_buffer()
        if password is not None:
            port.write(f"unlock {password}\n".encode("utf-8"))
            # The board derives the key with PBKDF2: give it a moment.
            reply = read_reply(port, 8, UNLOCKED, "incorrecta", "Espera", "no tiene contraseña")
            if reply is None or UNLOCKED not in reply and "no tiene contraseña" not in reply:
                print(reply or "La manilla no respondió al desbloqueo.", file=sys.stderr)
                return 1
        port.write(line.encode("utf-8"))
        reply = read_reply(port, 5, SAVED, LOCKED)
        if reply is not None and LOCKED in reply:
            print("La consola tiene contraseña: vuelve a ejecutar con --unlock.", file=sys.stderr)
            return 1
        if reply is not None:
            print(reply, file=sys.stderr if reply.startswith("Error:") else sys.stdout)
            return 0 if SAVED in reply else 1
    print("La manilla no respondió; revisa el puerto y que el firmware esté corriendo.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
