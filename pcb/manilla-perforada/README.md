# Manilla minera v2 en placa perforada

La misma manilla de la [v2](../manilla-v2/README.md), armada a mano en una placa
perforada de doble cara en vez de mandarla a fabricar.

- **Mismo circuito y mismos pines:** el firmware (`esp32-device/config/settings.example.json`) no cambia.
- **Misma disposición:** DevKitC con el USB hacia el codo, pantalla, MLX, LED y botones hacia la mano, sensores en la franja cercana, batería debajo.
- **Verificado por programa:** `tools/plano.py` coloca cada pieza en su agujero y define los puentes y cables. Luego compara las conexiones con el esquemático de la v2. El resultado es idéntico: ningún corto, ninguna conexión abierta y nada bajo la antena.

![Cara superior](plano-cara-superior.svg)
![Cara inferior](plano-cara-inferior.svg)

## Por qué no alcanza la placa de 4 × 6 cm

Una placa de 4 × 6 cm tiene unos 14 × 20 agujeros, y la manilla necesita bastante más:

- **La DevKitC sola:** cada tira tiene 22 pines en línea y las dos tiras están a 9 filas de distancia.
- **La v2 completa:** mide 113 × 48 mm.

Sirve para practicar soldadura o para probar un módulo suelto.

## Qué comprar

Para **una** manilla. Conviene comprar algunas resistencias, diodos y transistores de repuesto.

### Lo que ya tienes

| Cant. | Módulo |
| --- | --- |
| 1 | ESP32-S3-DevKitC-1 (oficial o clon ancho tipo YD-ESP32-S3) |
| 1 | OLED 0,96" SSD1306 I2C (GND-VCC-SCL-SDA) |
| 1 | GY-906 MLX90614 |
| 1 | DFRobot SEN0564 (CO) |
| 1 | INMP441 |
| 1 | LiPo 3,7 V 1200 mAh, 55 × 27 × 9 mm, con enchufe JST rojo |

### Placa y módulos de energía

| Cant. | Componente | Notas |
| --- | --- | --- |
| 1 (mejor 2) | Placa perforada **doble cara**, agujeros metalizados, paso 2,54 mm, **9 × 15 cm** | Es el tamaño común más chico en que cabe. La de 8 × 12 cm queda corta |
| 1 | Cargador **TP4056 micro-USB con protección** (placa 03962A, pads B+ B- OUT+ OUT-) | El mismo de la v2 |
| 1 | Elevador **MT3608** ajustable de 2 A | El mismo de la v2 |

### Semiconductores

La v2 usa piezas SMD. Aquí van piezas de patas largas, salvo los dos AO3401A, que no tienen un reemplazo pasante bueno para 3,7 V.

| Cant. | Componente | Ref. | En lugar de (v2) |
| --- | --- | --- | --- |
| 2 | **AO3401A** (MOSFET P, SOT-23, marcado "A19T") | Q1, Q2 | — |
| 2 | **Adaptador SOT-23 a 2,54 mm** (plaquita "SOT23 to DIP") + 3 pines macho cada uno | Q1, Q2 | — |
| 1 | **2N2222A** NPN TO-92 (sirve PN2222A o S8050) | Q4 (motor) | AO3400A |
| 1 | **2N3906** PNP TO-92 (sirve S8550) | Q3 (buzzer) | MMBT3906 |
| 1 | **1N5819** Schottky 1 A | D2 (5 V) | SS14 |
| 2 | **1N4148** | D3, D4 | 1N4148W |
| 1 | LED RGB 5 mm **cátodo común**, 4 patas | D1 | igual |

> **Ojo con el orden de las patas de los TO-92.** El 2N2222A, el 2N3906, el S8050 y el S8550 son E-B-C. El BC547/BC557 es C-B-E. Al soldar, guíate por la letra de cada pata en el plano, no por hacia dónde mira el lado plano. Ante la duda, mídelo con el multímetro en modo diodo.

### Resistencias (1/4 W de cuerpo chico o 1/6 W) y condensadores

Las resistencias van entre agujeros separados por 3 pasos (7,6 mm): con cuerpo de 6 mm o menos se doblan cómodas.

| Cant. | Valor | Ref. | Notas |
| --- | --- | --- | --- |
| 2 | 47 Ω | R7, R8 | LED verde y azul |
| 1 | 120 Ω | R6 | LED rojo |
| 2 | **1 kΩ** | R2, **R4** | R4 era de 100 Ω en la v2. Ahora alimenta la base de un transistor, no la compuerta de un MOSFET |
| 1 | 10 kΩ | R3 | |
| 4 | 100 kΩ | R1, R5, R9, R10 | |
| 4 | 100 nF cerámico | C3, C4, C5, C6 | |
| 2 | 220 µF **16 V** electrolítico radial, Ø 6,3 × 11 mm | C1, C2 | Se sueldan acostados (quedan a 6,5 mm) |

### Interfaz y conectores

| Cant. | Componente | Ref. | Notas |
| --- | --- | --- | --- |
| 3 | Pulsador 12 × 12 mm, 4 patas, 7,3 mm de alto, con capuchón redondo | SW1-SW3 | Grandes, para usarlos con guantes |
| 1 | Interruptor deslizante SPDT de 3 patas **a 2,54 mm**, en ángulo | SW4 | El de la v2 (OS102011MA1Q) tiene patas a 2 mm y no calza. Si solo encuentras el vertical (tipo SS12D00), dobla sus patas 90° para que la palanca salga por el borde del codo |
| 1 | Buzzer **activo** 3 V, Ø 12 mm, patas a 7,6 mm, ≤ 9,5 mm de alto | BZ1 | Va bajo la OLED |
| 1 | Motor vibrador de moneda 3 V, Ø 10 mm, con adhesivo | M1 | Cara inferior |
| 2 (mejor 3) | Tira hembra 1 × 40, paso 2,54 mm, 8,5 mm de alto | J1-J7 | Se cortan 22 + 22 + 4 + 4 + 3 + 3 + 3. Cada corte pierde un pin |
| 1 | Tira macho 1 × 40 recta | J8 y patas | J8 (2 pines: ahí calza el enchufe rojo de la batería), patas del MT3608 y de los adaptadores |

### Cables, montaje y herramientas

| Cant. | Material | Para qué |
| --- | --- | --- |
| 1 m | Alambre de cobre estañado desnudo, 0,5 mm (24 AWG) | Los 40 puentes. También sirven las patas cortadas de las resistencias |
| 1 m rojo + 1 m negro | Cable flexible 22-24 AWG | Los 12 cables de energía (batería, GND, 5 V, SYS) |
| 3 m, varios colores | Cable fino 26-30 AWG (de wire-wrap, tipo Kynar) | Los 21 cables de señal y de 3V3 |
| 1 | Cinta de espuma doble contacto de 1-2 mm | Pegar el MT3608 y el TP4056 |
| ~55 × 27 mm | Espuma aislante doble contacto de 2 mm | Pegar la batería y aislar las soldaduras de abajo |
| 1 | Cinta kapton o aislante | Cubrir la cara inferior bajo la batería |
| 2 | Correa de velcro de 20-25 mm, ~25 cm | Sujeción al antebrazo |
| — | Estaño 0,6-0,8 mm con flux, termocontraíble fino, bridas pequeñas | |
| — | Cautín de punta fina, multímetro, pelacables, alicate de corte, cúter y regla metálica, lija | |

## Cómo se organiza la placa

Se usa un rectángulo de **43 × 19 agujeros**: columnas 1-43 (la 1 en el codo) y filas A-S (la A en el lado lejano, el que queda lejos del cuerpo).

```text
  CODO: USB, carga y ON/OFF                                                       MANO
         col 1                         col 24  25-26  27 ........... 37   38-43
 fila A  ┌─ J1 ─────────────────────────────┐  ░░░   [MLX]     (LED)      SUBIR
         │ ESP32-S3 DevKitC-1               │  ░░░  ┌──────────────┐
         │ debajo: encendido, motor,        │  ░░░  │     OLED     │      OK
         │ resistencias y 3V3 (≤ 8 mm)      │  ░░░  │ (buzzer y Q3 │
 fila J  └─ J3 ─────────────────────────────┘  ░░░  │   debajo)    │      BAJAR
         [ MT3608 ]            [CO]    (MIC)        └──────────────┘
 fila S                                             Q1 J8
         cara inferior: TP4056 y motor en el codo, batería en la mitad de la mano
         ░ = antena de la DevKitC: sin nada en ninguna cara
```

- **`plano-cara-superior.svg`:** dónde va cada pieza, vista desde arriba.
- **`plano-cara-inferior.svg`:** puentes y cables, **vista desde abajo** (el codo queda a la derecha).
- **[`cableado.md`](cableado.md):** tres tablas.
  - Cada pieza con el agujero de cada pata.
  - Los 40 puentes (P1-P40).
  - Los 33 cables, con el largo a cortar y el calibre.

  Los agujeros se nombran fila + columna: `D7` es la fila D, columna 7.
- **Puente:** alambre desnudo por la cara inferior. Une **todos** los agujeros por los que pasa.
- **Cable:** aislado. Solo une sus dos extremos, y su recorrido en el plano es orientativo.
  - En la cara inferior, cada cable se suelda sobre la pata o la gota de estaño del agujero indicado. No hace falta meterlo en el agujero.
  - Ningún agujero recibe más de dos cables.
- **Zona rayada:** queda bajo la antena de la DevKitC. Ahí no va nada en ninguna de las dos caras: ni piezas, ni puentes, ni cables.

## Cortar la placa

1. Imprime los dos planos **al 100 %** (ábrelos en el navegador y desactiva "ajustar a la página"). Comprueba con una regla que 10 cuadros miden 25,4 mm.
2. **Marca la placa:** cuenta 45 × 21 líneas de agujeros (43 × 19 útiles más una línea de corte por lado).
   - **Correas cosidas o con bridas:** deja además **2 filas extra en cada borde largo** (por fuera de la A y de la S).
3. **Corta por el centro de la línea de corte:**
   1. Raya varias veces con el cúter y la regla, por las dos caras.
   2. Quiébrala sobre el borde de la mesa.
   3. Lija el canto.

   Queda de unos 112 × 51 mm, o 112 × 61 mm con las filas para las correas.
4. Con plumón fino, marca en **las dos caras** el borde del **CODO**, la **fila A** y las columnas 1, 5, 10, 15… Así no te pierdes al dar vuelta la placa.

## Montaje

Se suelda de lo más bajo a lo más alto. Los puentes y cables van después de las piezas, para no tapar los agujeros con estaño.

1. **Piezas bajas (cara superior):**
   - Resistencias, diodos y cerámicos.
   - Respeta la polaridad de los diodos: la `K` es la banda.
   - Las patas que sobran pueden servir de puente en la cara inferior.
2. **Transistores, adaptadores de Q1/Q2, electrolíticos acostados y SW4.**
   - **Adaptadores:** suelda primero cada AO3401A en su adaptador, luego los pines macho. El orden debe quedar G-S-D como en el plano: compáralo con la serigrafía del adaptador.
   - **Electrolíticos:** la pata `+` es la larga, y la franja marca el `−`.
3. **Zócalos:** enchufa las tiras hembra **en el propio módulo** (DevKitC, OLED, MLX, CO, micrófono), apóyalo en la placa y suelda las tiras así. Quedan perfectamente alineadas.
   - **DevKitC-1 oficial:** J3 va en la fila **J**.
   - **Clon ancho (25,4 mm):** J3 va en la fila **K**, que está libre. Suma un puente corto de K a J en las columnas 3, 4, 17, 18, 19, 21 y 24.
4. **Pulsadores, buzzer, J8 y el LED.**
   - **LED:** suéldalo levantado unos 5 mm, para que se vea por encima de los módulos.
   - **Pulsadores:** de cada uno se usan dos patas en diagonal (la de "señal" y la de GND). Así no importa cómo estén unidas por dentro.
5. **Puentes P1-P40** (cara inferior), siguiendo la tabla.
   - Empieza por las barras largas: GND en la fila I (P20), 3V3 en la columna 20 (P23) y GND de la mano (P27, P30).
   - Al terminar cada uno, márcalo en la tabla.
6. **Cables 1-32** (cara inferior).
   - Corta cada uno con el largo de la tabla y pela 3 mm por punta.
   - Los que pasan bajo la batería deben quedar planos.
7. **TP4056** (cara inferior), **antes** de pegar el MT3608:
   1. Pégalo con espuma, con sus componentes hacia afuera y el micro-USB en el borde del codo.
   2. Une sus pads con alambre corto a los agujeros de la tabla: `B+` a R11, `B−` a O11 y `OUT−` a M11. Conecta según el **rótulo impreso** de cada pad, no según la posición del dibujo.
   3. Esos agujeros quedan tapados por el MT3608: suelda por abajo y corta al ras por arriba.
8. **MT3608** (cara superior), con `OUT` hacia el codo y los `+` hacia la DevKitC:
   1. Recorta la espuma para que no tape N14 ni Q14.
   2. Mete una pata (de pin macho o de resistencia) por `IN+` hasta N14 y otra por `IN−` hasta Q14, y suéldalas a sus pads y por abajo.
   3. Pon el cable 33 de su `OUT+` al agujero L2.
9. **Motor** (cara inferior): pégalo dentro del círculo. Su cable rojo va a C13 (`+`) y el negro a C10.

## Probar antes de enchufar nada

**Sin batería y sin módulos enchufados**, mide con el multímetro en continuidad:

1. **Cortos:** no debe sonar entre GND y 3V3, ni entre GND y 5V (pines 2 y 21 de J1), ni entre GND y `B+` del TP4056.
2. **Conexiones:** revisa cada cable de la tabla de punta a punta. Para ver que una pata llega a donde debe, la tabla de piezas dice en qué agujero está.
3. **Batería:** `+ROJO` de J8 (S29) debe llegar a la D de Q1 (R30), la S de Q1 (R29) al `B+` del TP4056 y `−NEGRO` (S28) al `B−`. Q1 no conduce en continuidad: se prueba por tramos.

**Ajuste del MT3608**, todavía sin la DevKitC:

1. Enchufa la batería (rojo en `+ROJO`) y pon SW4 en ON.
2. Gira el trimmer hasta medir **5,2 V** entre el `OUT+` del MT3608 y GND.
3. En el pin 5V del zócalo (J1-21, agujero A4) deben quedar unos 4,9 V. Si SW4 enciende al revés, basta con usarlo invertido.
4. Recién entonces enchufa la DevKitC y el resto de los módulos.

## Cerrar y llevarla puesta

- **Batería:** cubre con kapton la zona de la cara inferior donde va. Pégala con la espuma de 2 mm en la mitad de la mano, dentro del rectángulo del plano, con el cable rojo a `+ROJO`.
- **Correas:**
  - **Con las filas extra:** cose o ata cada correa de velcro con bridas por los agujeros libres, una cerca del codo y otra cerca de la mano. Van del borde lejano, alrededor del brazo, al borde cercano.
  - **Sin las filas extra:** pégalas bajo la espuma de la batería con pegamento caliente.
- **Brazo derecho:** igual que en la v2, se gira 180° y se cambia en el firmware:

  ```text
  config set {"display":{"rotate":2},"buttons":{"up":6,"down":5}}
  ```

## Regenerar

Los planos y `cableado.md` salen del script, que solo usa la biblioteca estándar de Python. No se editan a mano.

```sh
python3 -I tools/plano.py
```

Si se mueve una pieza, un puente o un cable en `tools/plano.py`, el script vuelve a comparar con el esquemático de la v2. Si hay un corto, una conexión abierta, un choque entre piezas o algo bajo la antena, no genera los planos y dice qué falla.
