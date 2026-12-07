# Seguridad

La central, la web y las manillas trabajan en la red local de la mina. Las
medidas apuntan a tres riesgos: alguien conectado a la misma Wi-Fi que escucha o
suplanta a la central, alguien que intenta entrar a la web adivinando
contraseñas o desde otro sitio, y alguien que toma una manilla y conecta un cable
USB.

| Capa | Medidas |
| --- | --- |
| Comunicaciones | HTTPS y WSS con una autoridad certificadora propia; la central rechaza la API, los WebSockets y la voz sin cifrar; HSTS. |
| Web | Política de seguridad de contenido (CSP) estricta, sin marcos de otros sitios, cookie de sesión HttpOnly, SameSite Strict y Secure, protección CSRF, reglas de contraseña en los formularios y desbloqueo de cuentas. |
| Central | Contraseñas con PBKDF2 (ASP.NET Identity) y política de contraseñas, bloqueo de cuenta tras 5 intentos, límites por IP, registro de actividad con IP, roles, credenciales de manilla guardadas como hash, límites de conexiones y tramas por manilla, contenedores sin root y de solo lectura. |
| Manilla | `wss://` y HTTPS con verificación del certificado y del nombre de la central, credencial atada a la central, consola serie protegida con contraseña y esperas crecientes tras errores. |

## Comunicaciones cifradas

`./start.sh` ejecuta `scripts/init-tls.sh`, que crea en `secrets/tls/` (fuera de
Git):

| Archivo | Qué es | Dónde se usa |
| --- | --- | --- |
| `ca.crt` | Certificado de la autoridad *Mining System CA* (EC P-256, 10 años). | Se instala en los navegadores y se carga en las manillas. Es público. |
| `ca.key` | Clave de la autoridad. | Solo firma certificados. No sale de la Raspberry y no se monta en ningún contenedor. |
| `server.crt`, `server.key` | Certificado de la central (EC P-256, 825 días) para `franco-rasp4.local`, `localhost`, el nombre `.local` del equipo y sus IP. | Nginx, como *secrets* de Compose. |

El script no reemplaza un certificado vigente. Lo vuelve a emitir con la misma
autoridad si faltan menos de 30 días para que venza o si cambian los nombres (por
ejemplo una IP nueva), así que ni los navegadores ni las manillas tienen que
volver a configurarse. Para agregar nombres o una IP fija:
`MINING_TLS_NAMES="central.mina 192.168.1.20"` en `.env`. Para forzar la
renovación: `scripts/init-tls.sh --renew` y `./start.sh`.

Nginx (puerto 443) acepta TLS 1.2 y 1.3 con suites de cifrado autenticado y
secreto hacia adelante (ECDHE con AES-GCM o ChaCha20). TLS 1.2 es el que usa el
ESP32. En el puerto 80:

- las páginas se redirigen a HTTPS (301);
- `/api`, `/hubs` y `/ws` responden 403: no se redirigen, porque un cliente que
  llega por ahí ya envió su cookie o su credencial sin cifrar y debe fallar a la
  vista;
- `/health` responde para las comprobaciones de salud.

El backend aplica la misma regla (`Mining:RequireHttps`), por si se le llega sin
pasar por Nginx. En HTTPS, `Strict-Transport-Security` hace que el navegador no
vuelva a intentar HTTP durante 180 días.

## Instalar la autoridad en los equipos

Sin la autoridad instalada, el navegador muestra «La conexión no es privada».
Copiar `secrets/tls/ca.crt` al equipo (por ejemplo con `scp`) y comprobar que la
huella SHA-256 sea la que imprime `scripts/init-tls.sh`:

```sh
openssl x509 -in ca.crt -noout -fingerprint -sha256
```

| Sistema | Cómo instalarla |
| --- | --- |
| Windows | Doble clic en `ca.crt` → *Instalar certificado* → *Equipo local* → *Colocar todos los certificados en el siguiente almacén* → **Entidades de certificación raíz de confianza**. |
| macOS | `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain ca.crt` |
| Ubuntu / Debian | `sudo cp ca.crt /usr/local/share/ca-certificates/mining-system.crt && sudo update-ca-certificates` |
| Firefox (cualquier sistema) | *Ajustes* → *Privacidad y seguridad* → *Ver certificados* → *Autoridades* → *Importar*, marcar «Confiar en esta CA para identificar sitios web». |
| Android | *Ajustes* → *Seguridad* → *Cifrado y credenciales* → *Instalar un certificado* → *Certificado de CA*. |
| iPhone / iPad | Abrir el archivo e instalar el perfil; luego *Ajustes* → *General* → *Información* → *Configuración de confianza de certificados* y activar *Mining System CA*. |

Luego abrir **https://franco-rasp4.local**. Chrome y Edge usan el almacén del
sistema; Firefox el suyo propio.

## Web

- **CSP**: `default-src 'self'`, sin scripts ni estilos en línea, sin `eval`, sin
  recursos externos y `frame-ancestors 'none'`. La web no puede cargarse dentro de
  otro sitio (`X-Frame-Options: DENY`), no comparte la ventana con otros orígenes
  (COOP) y no pide cámara, micrófono, ubicación ni USB (`Permissions-Policy`).
- **Sesión**: cookie `mining.session` HttpOnly (no la lee JavaScript),
  SameSite Strict y Secure, de ocho horas. No hay tokens en `localStorage`.
- **CSRF**: toda mutación exige la cabecera `X-Mining-Client: web` y un origen
  autorizado.
- **Contraseñas**: los formularios piden al menos 10 caracteres con letras y
  números; la central completa la validación.
- **Usuarios**: una cuenta bloqueada aparece como «Bloqueada hasta …» y un
  administrador puede **Desbloquear**.

## Central

- **Contraseñas** con PBKDF2 de ASP.NET Identity y sal por usuario. Las nuevas
  deben tener entre 10 y 128 caracteres, combinar letras y números, no ser
  comunes (`password123`, `contraseña-123`, …) ni contener el correo o el nombre.
  Cambiarla exige la actual y no admite repetirla.
- **Bloqueo de cuenta**: 5 contraseñas incorrectas seguidas bloquean la cuenta 15
  minutos (`Mining:Security:MaxFailedLogins`, `LockoutMinutes`). Bloqueada,
  responde 423 aunque la contraseña sea correcta. Un administrador puede
  desbloquearla antes o asignarle una contraseña nueva.
- **Límites por IP**: login y configuración inicial (`Mining:LoginAttemptsPerMinute`),
  subida de voz y 30 conexiones de manilla por minuto.
- **Registro de actividad**: inicios de sesión y bloqueos con la IP de origen,
  cierres de sesión, desbloqueos y los cambios de usuarios, manillas y avisos.
  Las contraseñas incorrectas y los sockets con una credencial de manilla
  inválida quedan en el log del backend con la IP.
- **Roles**: Admin, Supervisor y Minero; los mineros no entran a la web.
- **Manillas**: la credencial (64 caracteres hexadecimales) se muestra una sola
  vez y se guarda como SHA-256. Desactivar la manilla o regenerar la credencial
  corta el socket en el momento. Cada socket puede enviar en promedio 30 tramas
  por segundo; si se excede, se cierra.
- **Servidor**: sin cabecera `Server` en el backend ni versión en Nginx, cuerpos
  de hasta 1 MB (3 MB la voz), MySQL sin puertos publicados, contraseñas de MySQL
  en archivos de `secrets/` con permisos restringidos, contenedores sin root, sin
  capacidades y con el sistema de archivos de solo lectura.

## Manilla

- **Enlace cifrado**: `wss://` para el WebSocket y HTTPS para la voz (TLS 1.2 con
  mbedTLS). La manilla verifica que el certificado lo firmó la autoridad de
  `connection.ca_cert` y que es para el nombre de `connection.url`; si no, corta
  antes de enviar la credencial y `status` muestra el motivo.
- **Sin cifrar solo a propósito**: `ws://` exige `"allow_insecure": true` y la
  manilla lo advierte en `status` y en el registro. La central actual lo rechaza.
- **Credencial atada a la central**: cambiar `url`, `ca_cert` o `allow_insecure`
  exige volver a escribir `api_key` en el mismo cambio. Así nadie con la consola
  puede redirigir la manilla a otro servidor para quedarse con la credencial.
- **Consola protegida**: `password set <nueva>` guarda un hash PBKDF2-HMAC-SHA256
  (20 000 iteraciones, sal aleatoria del generador por hardware) en la NVS. La
  consola arranca bloqueada y solo responde `help`, `status` y `unlock`; se
  bloquea sola tras 5 minutos sin comandos o con `lock`. Tras 3 errores espera
  30 s, y la espera se duplica hasta 15 min; reiniciar no la acorta.
- **Secretos ocultos**: `config` muestra `********` en lugar de las contraseñas
  Wi-Fi y la credencial.

### Enlazar una manilla con la central

1. En la web, **Manillas** → registrar la manilla y copiar la credencial (se
   muestra una vez).
2. Con la manilla conectada por USB, desde `esp32-device/`:

   ```sh
   ~/.platformio/penv/bin/python tools/configure.py --port /dev/cu.usbmodem1101 \
       --ca ../secrets/tls/ca.crt --ask-api-key config/settings.json
   ```

   `config/settings.json` lleva las redes Wi-Fi y `"url": "wss://franco-rasp4.local/ws/device"`.
   Si la consola tiene contraseña, agregar `--unlock`.
3. En la consola, `status` debe decir `Cifrado: wss:// con TLS…` y
   `Central: conectada`.
4. Proteger la consola: `password set <nueva>`.

Una manilla con firmware anterior (solo `ws://`) arrancaría en modo seguro con
el firmware nuevo. Antes de grabarlo, `config set {"connection":{"allow_insecure":true}}`
la mantiene funcionando con una central sin TLS hasta completar el paso 2.

## Recuperación

| Situación | Qué hacer |
| --- | --- |
| Cuenta bloqueada | Esperar 15 minutos o pedir a un administrador **Desbloquear** en *Usuarios*. |
| Contraseña de la consola de la manilla olvidada | `pio run -t erase` y volver a grabar: borra también la configuración y la credencial. Regenerar la credencial en la web y enlazarla de nuevo. |
| Manilla perdida o robada | Desactivarla o regenerar su credencial en la web: la anterior deja de servir al instante. |
| Clave de la autoridad expuesta | Borrar `secrets/tls/`, ejecutar `./start.sh` (crea una autoridad nueva), instalar el nuevo `ca.crt` en los equipos y cargarlo en cada manilla con su credencial. |

## Limitaciones conocidas

- **Flash de la manilla sin cifrar**: con la placa y un cable USB se puede leer la
  flash con `esptool` (credencial y contraseñas Wi-Fi incluidas) o grabar otro
  firmware. Lo cierran *flash encryption* y *secure boot* del ESP32-S3, que
  queman eFuses de forma irreversible; no se activan en el prototipo. La
  mitigación es desactivar o regenerar la credencial de una manilla perdida.
- **Vencimiento de certificados en la manilla**: al conectar no tiene hora, así
  que no comprueba fechas; la validez se controla al emitirlos en la central.
- **Autoridad local**: no es pública, hay que instalarla en cada equipo. Para una
  instalación con dominio propio puede reemplazarse por un certificado de una
  autoridad pública y cargar esa autoridad en las manillas.
- **Sin segundo factor** para la web y sin cifrado propio de los datos de MySQL ni
  de los respaldos: proteger el acceso a la Raspberry y a los archivos de
  respaldo.
