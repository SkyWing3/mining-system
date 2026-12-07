#!/usr/bin/env bash
# Autoridad certificadora local y certificado de la central para HTTPS y WSS.
#
#   scripts/init-tls.sh            crea lo que falte (no reemplaza un certificado vigente)
#   scripts/init-tls.sh --renew    vuelve a emitir el certificado de la central
#
# Nombres extra (DNS o IP), separados por espacios: MINING_TLS_NAMES="central.mina 192.168.1.20".
# Se incluyen siempre franco-rasp4.local, el nombre .local de este equipo, localhost y sus IP.
#
# secrets/tls/ca.crt es lo que se instala en los navegadores y se carga en la manilla.
# secrets/tls/ca.key firma los certificados: no sale de este equipo.
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
tls_dir="${MINING_SECRETS_DIRECTORY:-$repo_root/secrets}/tls"
renew=false
case "${1:-}" in
  '') ;;
  --renew) renew=true ;;
  *) printf 'Uso: scripts/init-tls.sh [--renew]\n' >&2; exit 2 ;;
esac

command -v openssl >/dev/null || { printf 'Falta openssl.\n' >&2; exit 1; }
umask 077
mkdir -p "$tls_dir"
chmod 700 "$tls_dir"
cd "$tls_dir"

# --- names -------------------------------------------------------------------
names=(franco-rasp4.local localhost 127.0.0.1)
short_host="$(hostname -s 2>/dev/null || hostname)"
[[ -n "$short_host" && "$short_host" != localhost ]] && names+=("${short_host%.local}.local")
# macOS announces its Bonjour name, which may differ from the host name (for example "-2" after a conflict).
if command -v scutil >/dev/null 2>&1; then
  bonjour_name="$(scutil --get LocalHostName 2>/dev/null || true)"
  [[ -n "$bonjour_name" ]] && names+=("$bonjour_name.local")
fi
if command -v hostname >/dev/null && hostname -I >/dev/null 2>&1; then
  for address in $(hostname -I); do [[ "$address" == *:* ]] || names+=("$address"); done
fi
for extra in ${MINING_TLS_NAMES:-}; do names+=("$extra"); done
unique=()
while IFS= read -r name; do unique+=("$name"); done < <(printf '%s\n' "${names[@]}" | awk 'NF && !seen[$0]++')
names=("${unique[@]}")

is_ip() { [[ "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; }
san=""
for name in "${names[@]}"; do
  if is_ip "$name"; then
    # The ESP32 TLS stack (mbedTLS 2.28) only compares DNS names, so an IP is listed both ways.
    san+="IP:$name,DNS:$name,"
  else
    san+="DNS:$name,"
  fi
done
san="${san%,}"

# --- certificate authority -------------------------------------------------------
if [[ ! -s ca.key || ! -s ca.crt ]]; then
  printf 'Creando la autoridad certificadora local...\n'
  openssl ecparam -name prime256v1 -genkey -noout -out ca.key
  openssl req -x509 -new -key ca.key -sha256 -days 3650 -subj "/O=Mining System/CN=Mining System CA" \
    -addext "basicConstraints=critical,CA:true,pathlen:0" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -addext "subjectKeyIdentifier=hash" -out ca.crt
  renew=true
fi

# --- server certificate ----------------------------------------------------------
if [[ -s server.crt && -s server.key && "$renew" == false ]]; then
  if ! openssl x509 -in server.crt -noout -checkend $((30 * 86400)) >/dev/null; then
    printf 'El certificado vence en menos de 30 días: se renueva.\n'
    renew=true
  elif [[ "$(cat server.names 2>/dev/null)" != "$san" ]]; then
    printf 'Cambiaron los nombres de la central: se renueva el certificado.\n'
    renew=true
  fi
fi
if [[ ! -s server.crt || ! -s server.key || "$renew" == true ]]; then
  printf 'Emitiendo el certificado de la central para: %s\n' "${names[*]}"
  openssl ecparam -name prime256v1 -genkey -noout -out server.key
  openssl req -new -key server.key -subj "/O=Mining System/CN=${names[0]}" -out server.csr
  extensions="$(mktemp)"
  trap 'rm -f "$extensions"' EXIT
  printf '%s\n' \
    "basicConstraints=critical,CA:false" \
    "keyUsage=critical,digitalSignature" \
    "extendedKeyUsage=serverAuth" \
    "subjectKeyIdentifier=hash" \
    "authorityKeyIdentifier=keyid" \
    "subjectAltName=$san" > "$extensions"
  # 825 days: the maximum that Apple platforms accept for a server certificate.
  openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -sha256 -days 825 \
    -extfile "$extensions" -out server.crt
  rm -f server.csr
  printf '%s' "$san" > server.names
fi

# The proxy runs as an unprivileged user inside its container and reads the mounted key; the
# folder stays private on the host. The CA key is never mounted.
chmod 600 ca.key
chmod 644 ca.crt server.crt server.key

printf 'Certificados en %s\n' "$tls_dir"
printf 'Huella SHA-256 de la autoridad (para comprobarla al instalarla):\n  %s\n' \
  "$(openssl x509 -in ca.crt -noout -fingerprint -sha256 | cut -d= -f2)"
