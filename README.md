# Mining System

Plataforma IoT de seguridad minera: una **manilla** con ESP32-S3 que mide CO y temperatura, alerta al minero con luz, sonido y vibración, envía reportes y mensajes de voz, y recibe avisos; y una **central** (ASP.NET Core 10, MySQL 8.4 y React 19) que guarda todo con trazabilidad y lo muestra en tiempo real. La central se ejecuta con Docker en una Raspberry Pi 4B. Un **gemelo digital** 3D permite probar la manilla en una mina simulada.

La manilla lee el sensor de CO SEN0564 por el ADC del ESP32-S3 y el termómetro infrarrojo MLX90614 por I²C, muestra los valores en una OLED, avisa por LED RGB, buzzer y motor vibrador al superar sus umbrales, envía reportes predefinidos y mensajes de voz grabados con el INMP441, y recibe avisos de la central. Las lecturas llegan a la web **en tiempo real** por WebSocket. La interfaz usa blanco y la paleta `#DEC1AF`, `#491A06`, `#373946`, `#852A3B`, `#6C4B68`, en modo claro y sin gradientes.

## Componentes en uso

| Parte | Carpeta | Tecnología |
| --- | --- | --- |
| Firmware de la manilla | [`esp32-device/`](esp32-device/README.md) | ESP32-S3-DevKitC-1 N16R8 · C++17 · Arduino-ESP32 sobre FreeRTOS · PlatformIO (`espressif32` 7.0.1) · ArduinoJson 7 · U8g2 · WebSockets · LittleFS |
| Placa de la manilla | [`pcb/manilla-v2/`](pcb/manilla-v2/README.md) | KiCad 10, generada con scripts Python y Freerouting. Variante a mano en [`pcb/manilla-perforada/`](pcb/manilla-perforada/README.md) |
| Central (API) | [`backend/`](backend) | .NET 10 · ASP.NET Core 10 · EF Core 10 · `MySql.EntityFrameworkCore` 10.0.9 · SignalR |
| Base de datos | — | MySQL 8.4 LTS (InnoDB), esquema versionado con migraciones de EF Core |
| Panel web | [`web-app/`](web-app) | React 19.2 · TypeScript 6 · Vite 8 · `@microsoft/signalr` 10 · lucide-react · IBM Plex |
| Despliegue | `compose.yaml`, `start.sh`, [`infra/`](infra) | Docker Compose (MySQL, API, Nginx) en Raspberry Pi 4B con Ubuntu Server LTS de 64 bits; mDNS `franco-rasp4.local` |
| Gemelo digital | [`simulation/`](simulation/README.md) | React 19 · React Three Fiber 9 · three.js 0.187 · WebGL 2 · Vitest · Playwright |
| Informe y documentación | [`docs/`](docs) | Informe de la tercera evaluación en XeLaTeX, contrato de API, MySQL y Docker |
| Videos | [`promo-video/`](promo-video) | Remotion 4 (video promocional y explicación técnica) |
| Manilla anterior | [`device/`](device) | Python en Raspberry Pi Zero 2 W. Se conserva como referencia y por su simulador de escritorio |

**Hardware de la manilla:** ESP32-S3-DevKitC-1 N16R8, OLED SSD1306 de 0,96", tres pulsadores, sensor de CO Fermion SEN0564, termómetro infrarrojo MLX90614 (GY-906), micrófono I²S INMP441, LED RGB de cátodo común, buzzer activo, micromotor vibrador, batería LiPo 1S de 1200 mAh, cargador TP4056 con protección y elevador MT3608.

## Central en la Raspberry Pi 4B (Docker)

En la Raspberry Pi 4B con **Ubuntu Server LTS de 64 bits**, Docker y Docker Compose disponibles, ejecutar:

```sh
./start.sh
```

Si Docker requiere permisos de administrador, usar `sudo ./start.sh`. El script crea la primera vez las contraseñas de MySQL y una autoridad certificadora local para HTTPS, compila las imágenes, inicia la API y la web-app, espera sus comprobaciones de salud y muestra la dirección de acceso. Usar el mismo comando para actualizar tras cambiar el código.

Para detener la central conservando los datos: `./start.sh --down` (o `sudo ./start.sh --down`). `./start.sh --help` muestra las opciones.

Instalar `secrets/tls/ca.crt` como autoridad de confianza en los equipos que abren la web y abrir **https://franco-rasp4.local**, usando el mDNS del servidor. Nginx termina TLS y redirige ambos WebSockets y la subida de voz; sin cifrar solo responde la redirección a HTTPS. Los datos, audios y sesiones se conservan en volúmenes. No hace falta crear `.env` ni instalar Node.js o .NET en el servidor.

Consultar [despliegue Docker](docs/docker.md) para configuración, actualizaciones, respaldos, mDNS y el contenedor opcional de la manilla Python, y [seguridad](docs/seguridad.md) para las medidas de la web, la central y la manilla, cómo instalar la autoridad y cómo enlazar las manillas por `wss://`.

## Desarrollo local

Requisitos: SDK .NET 10, Node.js 22.12+ (o 24+), npm, Python 3.10+ (pruebas) y PlatformIO (firmware).

Configurar primero MySQL según [docs/mysql.md](docs/mysql.md). Desde la raíz:

```sh
./scripts/dev.sh
```

Abrir **http://localhost:5173**. La API se ejecuta en **http://localhost:5080**. El primer acceso permite crear el administrador; no hay cuentas ni contraseñas predeterminadas. En accesos posteriores aparece el login. Ctrl+C detiene ambos servicios.

También se pueden iniciar por separado:

```sh
# Terminal 1
ASPNETCORE_ENVIRONMENT=Development dotnet run --project backend/backend.csproj --no-launch-profile

# Terminal 2
cd web-app
npm ci
npm run dev
```

Vite redirige `/api` y `/hubs` a la API para conservar las cookies en el mismo origen. Se puede cambiar el destino con `MINING_API_TARGET`. La configuración privada `launchSettings.json` del SDK puede contener puertos distintos; usar `--no-launch-profile`. Las migraciones se generan con la herramienta local: `dotnet tool restore && dotnet dotnet-ef migrations add Nombre --project backend/backend.csproj`.

## Flujo de uso

1. Crear el administrador desde la pantalla inicial.
2. En **Usuarios**, crear mineros y, si corresponde, supervisores. Las contraseñas tienen un mínimo de 10 caracteres.
3. En **Manillas**, registrar cada dispositivo, su zona y su minero. Cada minero puede tener una manilla activa. Guardar la credencial que se muestra una sola vez.
4. Configurar la manilla con la red Wi-Fi, la dirección de la central y esa credencial (ver [Manilla ESP32-S3](#manilla-esp32-s3)).
5. Encender la manilla. Sus lecturas aparecen al instante en **En vivo**.
6. En la OLED, abrir **Mensajes**, seleccionar un reporte y confirmar **Enviar**, o abrir **Voz** para grabar un mensaje.
7. La central recibe el mensaje al instante en **Mensajes**, **Vista general** y, si es crítico, **Alertas**; las grabaciones aparecen en **Voz**.
8. Desde **Avisos** o desde la fila de una manilla se envía un aviso; su estado pasa de Pendiente a Entregado y Leído cuando el minero lo confirma con Enter.

| Rol | Permisos |
| --- | --- |
| Administrador | Monitoreo en vivo, mensajes, voz, avisos, revisión interna de alertas, manillas, gestión de usuarios, actividad y su cuenta. |
| Supervisor | Monitoreo en vivo, mensajes, voz, avisos, revisión interna de alertas, manillas, actividad y su cuenta. |
| Minero | Identidad del portador de la manilla; envía reportes y voz desde el dispositivo. No accede al panel de operaciones. |

Los reportes del menú son predeterminados: **Ayuda**, **Todo bien**, **Hay derrumbe**, **Presencia de gas**, **Compañero herido**, **Necesito evacuar**, **Necesito suministros** y **Saliendo de la mina**. La manilla envía además **Alarma de CO** y **Alarma de temperatura** cuando un sensor entra en peligro, con el valor medido. La web permite buscar (sin distinguir tildes), filtrar y exportar la página actual del historial. Marcar una alerta como revisada registra autor y fecha dentro de la central; no declara resuelto el incidente. Para comunicarse con el minero se usan los **avisos** predefinidos.

## Manilla ESP32-S3

El firmware de [`esp32-device/`](esp32-device/README.md) separa la lógica portable (`lib/core`, sin dependencias de Arduino y con pruebas en el computador) de los controladores y las tareas de FreeRTOS (`src`). Usa el mismo protocolo que la central espera, así que la API y la web no dependen del hardware.

### Placa

[`pcb/manilla-v2/`](pcb/manilla-v2/README.md) es la placa de la manilla: un brazalete de doble cara con orejas para dos correas, que se lleva en el antebrazo.
- **Módulos:** la DevKitC y todos los módulos (OLED, MLX90614, SEN0564 e INMP441) se enchufan en zócalos.
- **Energía:** cargador TP4056 micro-USB y elevador MT3608 en módulos; la batería LiPo se enchufa por su conector.
- **Alertas:** LED RGB, buzzer y motor van soldados en la placa.
- **Interfaz:** pantalla y botones de 12 mm en el extremo de la mano.

Incluye el paquete de fabricación (Gerbers, lista de compras, planos 1:1 y modelo 3D). [`pcb/manilla-perforada/`](pcb/manilla-perforada/README.md) arma el mismo circuito a mano en una placa perforada de doble cara. La [v1](pcb/manilla-portadora/README.md), con chips sueltos y cables JST, queda como referencia.

| Función | GPIO | Función | GPIO |
| --- | --- | --- | --- |
| SEN0564 (ADC1) | 4 | I²C SDA / SCL (OLED y MLX90614) | 8 / 9 |
| Botones subir / bajar / OK | 5 / 6 / 7 | Motor | 10 |
| LED R / G / B | 15 / 16 / 17 | INMP441 SCK / WS / SD | 41 / 42 / 40 |
| Buzzer | 18 | Batería (VBAT/2, reservado) | 1 |

### Compilar, grabar y configurar

```sh
cd esp32-device
pio test -e native                       # pruebas de la lógica, sin placa
pio run -e esp32-s3-n16r8 -t upload      # placa N16R8 (16 MB); esp32-s3-n8 para 8 MB
pio device monitor                       # consola serie a 115 200 baudios
```

Si la grabación no arranca, mantener **BOOT** al conectar la placa y luego presionar **RST**. La configuración vive en la flash y se cambia por la consola, sin recompilar. Para enlazarla con la central hacen falta el Wi-Fi, la credencial de la web y el certificado de la autoridad de la central; `tools/configure.py` lee el certificado y pide la credencial sin mostrarla:

```sh
~/.platformio/penv/bin/python tools/configure.py --port <puerto> --ca ../secrets/tls/ca.crt --ask-api-key config/settings.json
```

Para llevarla en el brazo derecho: `config set {"display":{"rotate":2},"buttons":{"up":6,"down":5}}`. También se puede enviar un archivo con `tools/configure.py --port <puerto> config/settings.json`.

Comandos útiles de la consola: `status` (incluye el cifrado del enlace), `config`, `password set <nueva>` y `unlock` para protegerla, `i2c scan` (debe ver `0x3C` y `0x5A`), `test outputs`, `test buttons`, `calibrate co baseline | reference <ppm> | estimate | clear`, `simulate gas | heat` (con `sensors.simulated`) y `restart`. La lista completa, las diferencias con la versión Python y lo pendiente de validar en la placa están en [esp32-device/README.md](esp32-device/README.md).

## Gemelo digital

[`simulation/`](simulation/README.md) es una aplicación web 3D con una mina ficticia de 1,9 km en dos niveles, un minero controlable y su manilla simulada, que ejecuta un port a TypeScript de la lógica del firmware. Incluye cuartos de gas y calor, una red Wi-Fi subterránea de 12 antenas y una central simulada. Todos los datos se rotulan como simulados y no se conecta con la central real.

```sh
cd simulation
npm install
npm run assets:fetch      # texturas CC0, una sola vez
npm run dev               # http://localhost:5180
```

## Informe de la tercera evaluación

[`docs/informe-3ra-evaluacion/`](docs/informe-3ra-evaluacion) contiene el informe en LaTeX (`informe_tercera_evaluacion.tex`), el PDF compilado, sus figuras, las fuentes, las evidencias de las pruebas y el modelo 3D interactivo de la maqueta (`maqueta/`). Se compila con XeLaTeX:

```sh
cd docs/informe-3ra-evaluacion
latexmk informe_tercera_evaluacion.tex   # usa XeLaTeX por el .latexmkrc
```

`LEEME.txt` describe requisitos y cómo compilarlo en Overleaf. Otros documentos: [contrato de API y tiempo real](docs/api.md), [MySQL](docs/mysql.md), [Docker](docs/docker.md) y el informe del gemelo digital (`docs/informe_simulacion.tex`).

## Videos

En la raíz están el video promocional (`mining-system-promo.mp4`), el de iniciación y la explicación técnica (`mining-system-explicacion-tecnica.mp4`). Sus fuentes están en [`promo-video/`](promo-video), un proyecto Remotion con las composiciones `MiningSystemTecnico` y las escenas del promocional:

```sh
cd promo-video
npm install
npm run dev               # Remotion Studio
```

## Manilla anterior en Python (Raspberry Pi Zero 2 W)

[`device/`](device) es la primera versión de la manilla, en Python. Usa el mismo protocolo y la central la acepta igual. Se conserva como referencia y por su simulador de escritorio, útil para probar la central sin hardware:

```sh
cd device
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n config/settings.example.json config/settings.json
# Editar settings.json: connection.url y connection.api_key
.venv/bin/python -m src.main --simulate --config config/settings.json
```

El simulador abre una ventana con la OLED, los botones (flechas y Enter), el LED, el buzzer y el motor. Sus sensores generan lecturas **marcadas como simuladas**; las teclas `g` y `t` fuerzan un pico de CO o de calor. En una Raspberry Pi con el hardware: `GPIOZERO_PIN_FACTORY=lgpio .venv/bin/python -m src.main --config config/settings.json`. En esta versión el SEN0564 se lee mediante un ADS1115; ver [OLED, sensores y alertas](docs/hardware/oled-buttons.md), [componentes](docs/componentes.tex) y [conexiones](docs/conexiones.tex).

## Entrega confiable

Sin credencial configurada, la manilla muestra **Sin configurar** y no declara mensajes enviados. Con credencial, cada mensaje, alarma automática y confirmación de aviso se guarda primero en una cola local durable con escritura atómica (LittleFS en el ESP32-S3, archivos JSON en la versión Python): **Guardado en cola**. Solo pasa a **Enviado a central** cuando la central confirma que lo guardó en MySQL. Si no hay red, permanece en cola y se reintenta al reconectar, incluso después de reiniciar. El identificador estable evita duplicados. Las grabaciones usan una cola equivalente de archivos WAV.

## Aplicación compilada

```sh
./scripts/build.sh
./scripts/serve.sh
```

Abrir **http://localhost:5080**: el mismo proceso ASP.NET sirve React, API y ambos WebSockets. No se necesita Vite en producción. `MINING_BIND_URL` cambia la dirección de escucha. Los scripts conservan la base de datos en `data/`.

[Servicio systemd](infra/mining-system.service) y [ejemplo de proxy Nginx](infra/nginx.conf.example) están disponibles para la Raspberry Pi 4. El servicio presupone un usuario `mining`, una instalación en `/opt/mining-system` y .NET en `/usr/bin/dotnet`; adaptar estos valores a la instalación. Para HTTPS, colocar las rutas Nginx dentro del bloque del dominio y su certificado (`scripts/init-tls.sh` crea uno de la autoridad local) y activar `Mining__RequireHttps=true`. La manilla se conecta por `wss://` con ese certificado.

## Datos y configuración

- MySQL: usuarios, asignaciones, mensajes, lecturas (con minero, manilla y zona del momento), mensajes de voz, avisos y actividad. Esquema versionado con EF Core, claves foráneas, índices, restricciones `CHECK` y triggers que impiden borrar o alterar el historial. En Docker utiliza el volumen `mysql-data`.
- `data/keys/`: claves persistentes para las cookies; `data/voice/`: grabaciones. Conservar ambas junto a la base de datos al reiniciar o respaldar.
- Colas de la manilla: en la flash del ESP32-S3 (`/out`, `/voice`); en la versión Python, `device/state/outbox/` y `device/state/voice/`. Datos y secretos quedan fuera de Git.
- `Mining__ConnectionString`: conexión a MySQL; admite contraseña separada mediante `Mining__PasswordFile`.
- `Mining__DataDirectory`: cambia la carpeta de claves de sesión, audios y configuración local del servidor. Fuera de los scripts, la carpeta predeterminada es `../data` respecto al directorio de contenido de ASP.NET.
- `Mining__AllowedOrigins__0`: origen adicional/autorizado para un frontend separado. En el despliegue integrado, el mismo origen funciona automáticamente.
- `Mining__Telemetry__PersistIntervalSeconds` (10): frecuencia de guardado de lecturas; además se guarda cada cambio de nivel, minero o zona. Todas se transmiten en vivo. El historial de lecturas es de solo inserción (ver [MySQL](docs/mysql.md#políticas-de-integridad)).
- `Mining__Voice__MaxBytes`, `Mining__Voice__MaxSeconds`, `Mining__Notices__ExpirationMinutes`, `Mining__PresenceWindowSeconds` y `Mining__LoginAttemptsPerMinute`: límites operativos; se validan al iniciar.
- Docker Compose carga `.env` automáticamente. Los scripts locales no: usar variables de entorno, User Secrets o `/etc/mining-system.env` con el servicio incluido.

Las sesiones usan cookies HttpOnly, SameSite Strict, expiración de ocho horas y contraseñas con hash. Las operaciones de la web requieren el encabezado `X-Mining-Client: web`. Los cambios de contraseña, rol, correo o estado invalidan las sesiones anteriores; las conexiones en vivo también se revocan. Las credenciales de manilla se guardan como hash y se validan en cada evento; renovar la credencial o deshabilitar la manilla cierra su socket en el momento. En el ESP32-S3, la credencial y la contraseña Wi-Fi quedan en la flash sin cifrar.

## Verificación

```sh
./scripts/test.sh
```

El script compila la API y React, ejecuta las pruebas unitarias .NET, lint, pruebas de la manilla Python, pruebas de integración contra MySQL y WebSockets reales, y pruebas de navegador con Playwright. Requiere MySQL y el cliente `mysql`; consultar [configuración y migración](docs/mysql.md). Utiliza bases de datos temporales y no crea usuarios de prueba en `data/`.

Pruebas por separado:

```sh
dotnet build backend/backend.csproj
dotnet test tests/backend.unit
device/.venv/bin/python -m unittest discover -s tests/backend -v
(cd web-app && npm run build && npm run lint && npm run test:e2e)
(cd esp32-device && pio test -e native)
(cd simulation && npm test)
(cd device && .venv/bin/python -m unittest discover -s tests -v)
```

| Conjunto | Cobertura |
| --- | --- |
| `esp32-device/test` (Unity, 68 pruebas) | Umbrales con histéresis, alertas, menú y OLED, configuración, colas durables, protocolo con la central y sensores. |
| `tests/backend.unit` (xUnit, 14 pruebas) | Validación WAV, política de guardado de telemetría, límites, catálogos, estados de avisos y jornada de Bolivia. |
| `tests/backend` (30 pruebas) | API real con MySQL: roles, sesiones, asignaciones, idempotencia, telemetría en vivo y guardado limitado, alarmas automáticas, avisos de punta a punta, voz, revocación de sockets. |
| `web-app/tests` (Playwright, 13 pruebas) | Registro, panel, filtros, alertas, reconexión, lecturas en vivo sin recargar, gráficos, avisos, voz, cuenta y navegación móvil. |
| `simulation` (Vitest, 106 pruebas) | Generador de la mina, colisiones, ambiente, radio y port del firmware. |
| `device/tests` | Manilla Python: configuración, controladores ADS1115/MLX90614, umbrales, salidas, menú, colas, cliente WebSocket y voz. |

Las pruebas de navegador generan capturas en `web-app/test-results/` (no versionadas).

## Alcance de sensores

La manilla muestrea cada `sensors.sample_seconds` (1 s) y transmite cada `connection.telemetry_seconds` (2 s). La central guarda y difunde temperatura ambiente y de objeto (MLX90614), CO del SEN0564 (en ppm solo con calibración; si no, su tensión) y el nivel de alerta. La placa v2 lleva la tensión de la batería al GPIO 1, pero el firmware todavía no la lee: la web la indica como **Sin sensor**.

El fabricante define el SEN0564 como sensor **cualitativo**. La manilla espera su precalentamiento (`warmup_seconds`) y solo informa ppm con una calibración de dos puntos (`calibrate co baseline` y `calibrate co reference <ppm>` en la consola del ESP32-S3). Sin calibración no se alarma por CO. Los umbrales de precaución y peligro son configurables (por defecto CO 35/200 ppm, ambiente 32/38 °C, objeto 60/90 °C) y deben ajustarse a la normativa y al análisis de riesgos de cada operación; la manilla es un prototipo académico y no reemplaza un detector de gases certificado.

Todos los módulos se alimentan a 3,3 V. La configuración del ESP32-S3 rechaza pines repetidos, los de arranque (0, 3, 45, 46), USB (19, 20), flash y PSRAM (26–37), LED de la placa (38, 48) y consola (43, 44), y el CO en un pin sin ADC1 (el ADC2 no funciona con el Wi-Fi activo). La validación eléctrica, la calibración y la autonomía deben comprobarse con la placa montada.

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `backend/` | API ASP.NET Core en capas: `Domain`, `Data` (EF Core y migraciones), `DTOs`, `Services`, `Realtime` (SignalR y WebSocket de manillas), `Workers`, `Controllers`, `Middleware`, `Configuration`. |
| `web-app/` | Central React: `api`, `realtime`, `hooks`, `layout`, `pages`, `components`, `forms`, `styles` y pruebas de navegador. |
| `esp32-device/` | Manilla en ESP32-S3 (PlatformIO): lógica portable en `lib/core`, controladores y tareas de FreeRTOS en `src`, pruebas nativas en `test`. |
| `pcb/manilla-v2/` | Placa de la manilla (brazalete enchufable) en KiCad 10, generada con scripts (`tools/`) y paquete de fabricación en `fabricacion/`. |
| `pcb/manilla-perforada/` | El circuito de la v2 armado a mano en placa perforada: planos de cada cara, cableado y lista de compras. |
| `pcb/manilla-portadora/` | Primera versión de la placa portadora (reemplazada por la v2). |
| `simulation/` | Gemelo digital 3D: aplicación `apps/twin-web` y paquetes de generación de la mina, gráficos, ambiente y manilla simulada. |
| `device/` | Manilla anterior en Python: `sensors`, `alerts`, `audio`, `communication`, `display`, `input`, `tools`, orquestación (`app.py`) y simulador. |
| `tests/` | Pruebas unitarias .NET, de integración de API/WebSockets y del despliegue Docker. |
| `docs/` | Informe de la tercera evaluación, [contrato de API y tiempo real](docs/api.md), MySQL, Docker, hardware e informes anteriores. |
| `promo-video/` | Proyecto Remotion de los videos promocional y técnico. |
| `scripts/` | Desarrollo, compilación, ejecución y pruebas. |
| `infra/` | Proxy Docker, cuenta de análisis de MySQL y plantillas de servicio para despliegue. |
| `compose.yaml` | Central Docker: MySQL, backend, web-app y almacenamiento persistente. |
| `compose.device.yaml` | Despliegue Docker opcional de la manilla Python (OLED, botones, sensores, alertas y micrófono). |
