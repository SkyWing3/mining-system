# Manilla minera v2 (placa portadora enchufable)

Brazalete de doble cara que se lleva en el antebrazo izquierdo, justo antes de
la muñeca, sujeto con dos correas.

- **Módulos enchufables:** todos los módulos que ya existen (ESP32-S3 DevKitC, OLED, MLX90614,
  SEN0564 e INMP441) se enchufan en zócalos hembra de 2,54 mm. No hay cables entre ellos y la placa.
- **Alertas soldadas en la placa:** el LED RGB, el buzzer, el motor vibrador y sus transistores.
- **Energía con módulos:** un cargador TP4056 micro-USB con protección (placa 03962A) y un elevador MT3608.
- **Batería sin soldar:** la LiPo se enchufa por su propio conector rojo.

Reemplaza a la [v1](../manilla-portadora/README.md), que usaba chips sueltos y cables JST.

![Vista superior](fabricacion/documentos/vista-superior.png)
![Vista inferior](fabricacion/documentos/vista-inferior.png)

## Cómo se usa

```text
        codo  ────────────────────────────────────────►  mano
       ┌─[ correa ]──────────────────────[ correa ]─┐
  USB  │ ┌──────────────────────────┐   [MLX] (LED)│ SUBIR
  ───► │ │   ESP32-S3 DevKitC-1     │  ┌─────────┐ │  ▢
  ON/  │ │  (antena hacia la OLED)  │  │  OLED   │ │  OK
  OFF  │ └──────────────────────────┘  │ 128x64  │ │  ▢
       │ [ MT3608 ]       [CO] (MIC)   └─────────┘ │ BAJAR
       └─[ correa ]──────────────────────[ correa ]─┘  ▢
         debajo: TP4056 (micro-USB al codo), batería y motor
```

- **Pantalla:** el texto se lee a lo largo del antebrazo.
- **Botones:** a la derecha de la pantalla, en el lado de la mano. Son de 12 mm, para usarlos con guantes.
  - El botón **OK** está a la altura del centro de la zona iluminada.
  - **SUBIR** queda en el lado lejano y **BAJAR** en el cercano.
- **Conectores en el extremo del codo:** el micro-USB de carga (cara inferior), el USB de la DevKitC (para programar) y el interruptor de encendido.
- **Brazo derecho:** se gira la manilla 180° y se cambia en el firmware la rotación de la pantalla y los botones de subir/bajar:

  ```text
  config set {"display":{"rotate":2},"buttons":{"up":6,"down":5}}
  ```

## Antes de mandarla a fabricar

Imprime `fabricacion/documentos/montaje-cara-superior-1a1.pdf` y
`montaje-cara-inferior-1a1.pdf` **al 100 %, sin ajustar a la página**. Comprueba con
una regla que el cuerpo de la placa mide 113 mm. Luego apoya cada módulo sobre el
papel y verifica:

1. **DevKitC:** en qué fila de J3 caen sus pines.
   - DevKitC-1 oficial: fila interior, a 22,86 mm de J1.
   - Clones anchos tipo YD-ESP32-S3: fila exterior, a 25,4 mm.

   Las dos filas están conectadas igual. Se suelda la tira hembra solo en la fila que calce.
2. **TP4056 (cara inferior) y MT3608:** cada agujero del módulo debe caer sobre un pad cuadrado,
   y el nombre impreso junto a cada agujero debe coincidir con el rótulo del pad (`B+`, `B-`, `OUT+`, `OUT-`, `IN+`, `IN-`).
   Las posiciones salen de los planos acotados de Components101 y coinciden, con menos de 0,5 mm de diferencia, con más de veinte huellas publicadas de estos módulos.
   - **TP4056 micro-USB con protección (03962A):** 26,2 × 17,2 mm. Visto desde sus componentes, con el USB a la izquierda,
     `OUT+ / B+ / B- / OUT-` quedan de arriba abajo en el borde derecho. `B±` está a 3,2 mm de `OUT±`.
     Sus pads en esta placa son de 2 × 2 mm (2,5 mm los `IN`): admiten unos ±0,7 mm de diferencia.
   - **MT3608 (el de 2 A, bobina "220"):** 37,2 × 17,3 mm, con `VIN` hacia el codo, componentes hacia arriba y
     los `+` en el lado **cercano**. Pads de 4 × 4 mm: admiten unos ±1,5 mm.
   - **Si no coincide**, cambia `TP4056_PADS` / `MT3608_PADS` en `tools/build_pcb.py` y regenera la placa.
     Un pad equivocado aquí invierte la batería o el elevador.
3. **OLED, MLX90614, SEN0564 e INMP441:** el orden de pines impreso en la placa debe coincidir con el del módulo.
   Se usaron las fotos de `docs/imagenes/`.
   - El INMP441 va con **el chip hacia arriba**: L/R-WS-SCK en el lado lejano y GND-VDD-SD en el cercano.

## Qué entregar al fabricante

`fabricacion/manilla-v2-gerbers.zip`: Gerbers de las dos caras (cobre, máscara,
serigrafía, pasta), contorno y taladros Excellon.

| Parámetro | Valor |
| --- | --- |
| Tamaño | 113 × 48 mm de cuerpo; 113 × 65 mm con las orejas de las correas |
| Capas | 2, FR-4 de 1,6 mm, cobre de 1 oz |
| Ranuras para correa | 4 recortes internos de 26 × 3 mm (correas o velcro de 20-25 mm) |
| Pista mínima | 0,25 mm (señales); potencia 0,45-0,6 mm |
| Separación mínima | 0,25 mm (también entre los planos de GND y los pads) |
| Vías | 33, de 0,8 mm con taladro de 0,4 mm |
| Taladros | 0,4 · 0,6 · 0,9 · 1,0 · 1,3 · 1,5 mm metalizados; 2 de 2,2 mm sin metalizar (apoyo de la OLED) |
| Borde | ningún cobre a menos de 0,5 mm del contorno |

Al cerrar esta versión, el ERC y el DRC daban **0 errores** y **0 conexiones pendientes**.
Solo quedan advertencias de serigrafía: referencias de componentes que tocan pads vecinos.
El fabricante recorta la serigrafía que cae sobre cobre.

## Archivos

| Ruta | Contenido |
| --- | --- |
| `manilla-v2.kicad_pro/.kicad_sch/.kicad_pcb` | Proyecto de KiCad 10 |
| `fabricacion/` | Gerbers en zip y [lista de compras](fabricacion/lista-de-compras.md) |
| `fabricacion/documentos/` | Esquemático PDF, planos de montaje 1:1 de cada cara, BOM CSV, posiciones SMD, modelo STEP (para una carcasa) y vistas |
| `fabricacion/documentos/revision-para-fabricante.pdf` | Un solo PDF (cobre de cada cara y planos de montaje) para los formularios que no aceptan zip |
| `tools/` | Scripts que generan todo lo anterior (ver [Regenerar](#regenerar)) |

## Circuito

### Energía

1. **Batería y protección contra inversión.** La LiPo se enchufa en J8 (cara inferior), un conector macho en ángulo de 2 pines. El enchufe rojo JST de la batería calza en él.
   - Un tira macho no tiene guía, así que el enchufe entra en los dos sentidos. Q1 (AO3401A) deja pasar la corriente solo con la polaridad correcta: si se enchufa al revés, no pasa nada.
   - El cable **rojo** va al pin marcado `+ ROJO`.
2. **Carga y protección.** El módulo TP4056 carga a 1 A desde su micro-USB. Su DW01 protege contra sobrecarga, sobredescarga y cortocircuito. La batería entra por `B+`/`B-` y la manilla sale por `OUT+`/`OUT-`.
3. **Encendido.** El interruptor deslizante SW4 no lleva corriente: solo baja la compuerta de Q2 (AO3401A), que conecta VBAT a SYS. Apagado, la batería se sigue cargando.
4. **5 V.** El módulo MT3608 sube SYS a 5,2 V. D2 (SS14) lo lleva al pin 5V de la DevKitC, cuyo regulador alimenta los 3,3 V de todo.
   - D2 también evita el choque con el USB de la DevKitC: se puede programar con la manilla encendida.
5. **Medición de batería.** VBAT/2 llega al GPIO 1 (R9, R10, C6). El firmware todavía no la lee.

Duración estimada con Wi-Fi activo: **4-5 h** con la batería de 1200 mAh. Carga completa: ~1,5 h.

### Mapa de pines

Coincide con `esp32-device/config/settings.example.json`, así que el firmware no necesita cambios.

| Función | GPIO | Función | GPIO |
| --- | --- | --- | --- |
| SEN0564 (ADC1) | 4 | I2C SDA / SCL (OLED y MLX90614) | 8 / 9 |
| Botones subir / bajar / OK | 5 / 6 / 7 | Motor (AO3400A, activo en alto) | 10 |
| LED R / G / B | 15 / 16 / 17 | INMP441 SCK / WS / SD (canal izquierdo) | 41 / 42 / 40 |
| Buzzer (MMBT3906, **activo en bajo**) | 18 | Batería (reservado) | 1 |

### Zócalos

El pin 1 es el pad cuadrado. Los nombres están impresos junto a cada pin.

| Zócalo | Pines | Módulo |
| --- | --- | --- |
| J1, J3 | Tiras hembra de 22 | DevKitC-1, USB hacia el codo |
| J2 | GND · VCC · SCL · SDA | OLED 0,96", pines arriba |
| J4 | VIN · GND · SCL · SDA (de lejos a cerca) | GY-906, sensor hacia arriba, cuerpo hacia la mano |
| J5 | A · VCC · GND | SEN0564, rótulos hacia el usuario |
| J6 / J7 | L/R · WS · SCK / GND · VDD · SD | INMP441, chip hacia arriba |

La antena de la DevKitC queda sobre una zona sin cobre en las dos caras. La OLED y el MLX90614 están a 5,6 mm de su extremo.

## Montaje

**Alturas (cara superior)**

- **Zócalos hembra:** de 8,5 mm. Con el separador de plástico de los pines macho, los módulos quedan a unos 11 mm de la placa.
- **Componentes bajo la DevKitC y la OLED:** miden menos de 10 mm (el buzzer, 9,5 mm).
- **Pulsadores:** 12 × 12 × 7,3 mm con capuchón redondo, para que queden a la altura del vidrio de la OLED (~14 mm).
- **LED RGB:** conviene soldarlo levantado ~5 mm, para que se vea por encima de los módulos.

**Orden**

1. **SMD de la cara superior:** Q1-Q4, D2-D4, resistencias y condensadores. Todos los SMD van arriba.
2. **Agujero pasante de la cara superior:** zócalos (J1, una fila de J3, J2, J4-J7), pulsadores, LED, buzzer y SW4.
3. **Cara inferior:**
   - J8 (se inserta por abajo y se suelda arriba).
   - Los dos cables del motor en M1: rojo en `+`. El motor se pega con su adhesivo dentro del círculo `MOTOR`.
4. **Módulos de energía.** Cada uno lleva **pines macho rectos** soldados en sus agujeros, con el plástico hacia la placa.
   - Se corta lo que sobresale bajo el plástico.
   - Se apoya el módulo sobre los pads cuadrados y se suelda cada pin a su pad, sin cables.
   - **TP4056:** en la cara inferior, componentes hacia afuera y micro-USB en el borde del codo.
   - **MT3608:** en la cara superior, en la franja cercana, con `IN` hacia el codo y los `+` hacia el borde cercano.
5. **Ajuste del MT3608**, sin la DevKitC:
   1. Enchufa la batería y enciende SW4.
   2. Gira el trimmer del MT3608 hasta medir **5,2 V** entre su `OUT+` y GND.
   3. En el pin 5V del zócalo (J1-21) deben quedar ~4,9 V.
   4. Recién entonces enchufa la DevKitC.
6. **Comprobaciones antes de cerrar:**
   - Con el multímetro en continuidad, `+ ROJO` de J8 debe ir al `B+` del TP4056 a través de Q1, y `- NEGRO` al `B-`.
   - SW4 en `ON` debe dar SYS ≈ VBAT. Si queda al revés, el interruptor de tu modelo conmuta del otro lado: basta con usarlo invertido.
7. **Batería:** debajo, con **espuma aislante de doble contacto de 2 mm**. Tapa las soldaduras de los pulsadores, zócalos y buzzer que caen bajo ella.
   - El cable rojo va a `+ ROJO`.
8. **Correas:** se pasan por las cuatro ranuras. Sirven dos correas de velcro de 20-25 mm, o una correa de reloj de 22 mm por lado.

## Regenerar

Los archivos de KiCad se generan con los scripts y no se editan a mano. Requiere el
servidor MCP de KiCad (`uv tool install mcp-server-kicad`) y Java para Freerouting.

```sh
PY=~/.local/share/uv/tools/mcp-server-kicad/bin/python
$PY -I tools/build_schematic.py   # esquemático desde las tablas de componentes y redes
$PY -I tools/build_pcb.py         # contorno con orejas, huellas, zonas prohibidas y clases de red
mkdir -p output/routing
$PY -I -c "from mcp_server_kicad import pcb; pcb.autoroute_pcb(pcb_path='$PWD/manilla-v2.kicad_pcb', output_dir='$PWD/output/routing', max_passes=40, timeout=1200)"
$PY -I tools/finish_pcb.py        # ensancha cuellos, planos GND, serigrafía y vías de costura
$PY -I tools/drc_summary.py       # DRC: 0 errores, 0 sin conectar
$PY -I tools/export_fab.py        # paquete de fabricación
```

- `tools/geometry.py`: contorno, orejas y ranuras.
- `tools/silkscreen.py`: rótulos.
- `tools/stroke_text.py`: dibuja con líneas el texto de la cara inferior para que se lea derecho desde abajo, porque la herramienta de texto no puede espejarlo.
