# Cableado de la manilla en placa perforada

Generado por `tools/plano.py` (no editar a mano). Agujeros: fila A-S (A en el lado lejano) y columna 1-43 (1 en el codo), vistos desde la cara superior.

## Dónde va cada componente

| Ref. | Componente | Cara | Agujeros |
| --- | --- | --- | --- |
| SW4 | Interruptor deslizante SPDT en ángulo | superior | GND C1, común D1, libre E1 |
| C1 | Electrolítico 220 µF (acostado) | superior | + B4, − B3 |
| Q2 | AO3401A en adaptador SOT-23 | superior | G D6, S D7, D D8 |
| R1 | Resistencia 100k | superior | 1 E7, 2 H7 |
| D2 | Diodo Schottky 1N5819 | superior | K G2, A K2 |
| R4 | Resistencia 1k | superior | 1 B9, 2 E9 |
| Q4 | Transistor NPN 2N2222A (TO-92) | superior | E F8, B F9, C F10 |
| R5 | Resistencia 100k | superior | 1 H9, 2 H12 |
| D4 | Diodo 1N4148 | superior | K E13, A E10 |
| C4 | Condensador cerámico 100 nF | superior | 1 D13, 2 D10 |
| R2 | Resistencia 1k | superior | 1 B14, 2 E14 |
| R8 | Resistencia 47 | superior | 1 B15, 2 E15 |
| R7 | Resistencia 47 | superior | 1 B16, 2 E16 |
| R6 | Resistencia 120 | superior | 1 B17, 2 E17 |
| R9 | Resistencia 100k | superior | 1 G13, 2 G16 |
| R10 | Resistencia 100k | superior | 1 H16, 2 H13 |
| C6 | Condensador cerámico 100 nF | superior | 1 H17, 2 I17 |
| C2 | Electrolítico 220 µF (acostado) | superior | + G20, − G19 |
| C3 | Condensador cerámico 100 nF | superior | 1 H20, 2 H19 |
| MT3608 | Módulo elevador MT3608 | superior | OUT+ L2, IN+ N14, IN− Q14 |
| TP4056 | Módulo cargador TP4056 con protección (03962A) | inferior | OUT− M11, B− O11, B+ R11 |
| J5 | Tira hembra 1 × 3 (SEN0564) | superior | A R17, VCC R18, GND R19 |
| C5 | Condensador cerámico 100 nF | superior | 1 Q17, 2 Q19 |
| J6 | Tira hembra 1 × 3 (INMP441) | superior | L/R N23, WS N24, SCK N25 |
| J7 | Tira hembra 1 × 3 (INMP441) | superior | GND Q23, VDD Q24, SD Q25 |
| J4 | Tira hembra 1 × 4 (GY-906) | superior | VIN A28, GND B28, SCL C28, SDA D28 |
| D1 | LED RGB 5 mm cátodo común | superior | R B34, K B35, G B36, B B37 |
| J2 | Tira hembra 1 × 4 (OLED) | superior | GND F31, VCC F32, SCL F33, SDA F34 |
| SW1 | Pulsador 12 × 12 mm (SUBIR) | superior | 1a B38, señal B43, GND D38, 2b D43 |
| SW2 | Pulsador 12 × 12 mm (OK) | superior | 1a H38, señal H43, GND J38, 2b J43 |
| SW3 | Pulsador 12 × 12 mm (BAJAR) | superior | 1a N38, señal N43, GND P38, 2b P43 |
| Q3 | Transistor PNP 2N3906 (TO-92) | superior | C H30, B H31, E H32 |
| R3 | Resistencia 10k | superior | 1 J34, 2 J31 |
| BZ1 | Buzzer activo 3 V, Ø 12 mm | superior | + M30, − M33 |
| D3 | Diodo 1N4148 | superior | K P30, A P33 |
| Q1 | AO3401A en adaptador SOT-23 | superior | G R28, S R29, D R30 |
| J8 | Tira macho 1 × 2 recta (batería) | superior | +ROJO S29, −NEGRO S28 |
| M1 | Motor vibrador de moneda Ø 10 mm | inferior | + C13, − C10 |

Las tiras de la DevKitC ocupan la fila A (J1) y la fila J (J3), de la columna 3 (pin 22, lado USB) a la 24 (pin 1, lado antena).

## Puentes (40, alambre desnudo por la cara inferior)

| N.º | Señal | Agujeros | Qué une |
| --- | --- | --- | --- |
| P1 | GND | A3 → B3 | J1-22 GND a C1 − |
| P2 | GND | C1 → C2 → B2 → B3 | SW4 GND a C1 − (así J1-22 queda a GND sin la DevKitC) |
| P3 | +5V | A4 → B4 | J1-21 5V a C1 + |
| P4 | PWR_EN | D1 → D6 → H6 → H7 | SW4 común, Q2 G y R1: PWR_EN |
| P5 | VBAT | D7 → E7 | Q2 S a R1: VBAT |
| P6 | BOOST | K2 → L2 | D2 A al cable del MT3608 |
| P7 | MOTOR | A9 → B9 | J1-16 GPIO10 a R4 |
| P8 | MOT_G | E9 → H9 | R4, base de Q4 y R5 |
| P9 | GND | F8 → I8 | emisor de Q4 a la barra GND |
| P10 | GND | H12 → I12 | R5 a la barra GND |
| P11 | MOT_N | C10 → F10 | motor −, C4, D4 A y colector de Q4 |
| P12 | +3V3 | C13 → E13 | motor +, C4 y D4 K (3V3) |
| P13 | +3V3 | E13 → F13 → F20 | 3V3 del motor a la barra (fila F) |
| P14 | BUZZER | A14 → B14 | J1-11 GPIO18 a R2 |
| P15 | LED_B | A15 → B15 | J1-10 GPIO17 a R8 |
| P16 | LED_G | A16 → B16 | J1-9 GPIO16 a R7 |
| P17 | LED_R | A17 → B17 | J1-8 GPIO15 a R6 |
| P18 | VBAT_SENSE | G16 → H16 → H17 | nodo de medición: R9, R10 y C6 |
| P19 | GND | H13 → I13 | R10 a la barra GND |
| P20 | GND | I1 → I19 | barra GND (fila I) |
| P21 | GND | I3 → J3 | J3-22 GND a la barra |
| P22 | GND | I4 → J4 | J3-21 GND a la barra |
| P23 | +3V3 | B20 → H20 | barra 3V3 (columna 20) |
| P24 | GND | G19 → I19 | C2 − y C3 a la barra GND |
| P25 | CO_OUT | Q17 → R17 | C5 al pin A del CO |
| P26 | GND | R19 → Q19 → Q23 → N23 | GND del CO, C5, GND y L/R del micrófono |
| P27 | GND | B28 → B27 → E27 → E37 | barra GND de la mano (fila E) desde el GND del MLX |
| P28 | GND | F31 → E31 | GND de la OLED |
| P29 | GND | B35 → E35 | cátodo del LED |
| P30 | GND | D37 → P37 | barra GND junto a los botones (columna 37) |
| P31 | GND | D38 → D37 | SW1 GND |
| P32 | GND | J38 → J37 | SW2 GND |
| P33 | GND | P38 → P37 | SW3 GND |
| P34 | GND | M33 → M37 | buzzer − a GND |
| P35 | GND | M33 → P33 | D3 A a GND |
| P36 | +3V3 | F32 → J32 → J34 | 3V3: VCC de la OLED, emisor de Q3 y R3 |
| P37 | BZ_B | H31 → J31 | base de Q3 a R3 |
| P38 | BZ_P | H30 → P30 | colector de Q3, buzzer + y D3 K |
| P39 | BAT_N | R28 → S28 | Q1 G a batería − |
| P40 | BAT_IN | S29 → S30 → R30 | batería + a Q1 D |

## Cables (33, aislados)

| N.º | Señal | Desde | Hasta | Cortar | Calibre | Qué une |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | VBAT | R11 | D7 | 60 mm | 22-24 AWG | VBAT: B+ del TP4056 a Q2 S |
| 2 | VBAT | R29 | R11 | 65 mm | 22-24 AWG | VBAT: Q1 S a B+ del TP4056 |
| 3 | BAT_N | S28 | O11 | 70 mm | 22-24 AWG | BAT_N: batería − a B− del TP4056 |
| 4 | GND | M11 | I11 | 30 mm | 22-24 AWG | GND: OUT− del TP4056 a la barra |
| 5 | GND | Q14 | M11 | 35 mm | 22-24 AWG | GND: IN− del MT3608 a OUT− del TP4056 |
| 6 | GND | C1 | I1 | 35 mm | 22-24 AWG | GND: SW4 a la barra |
| 7 | +5V | G2 | B4 | 35 mm | 22-24 AWG | 5V: D2 K a C1 + (J1-21) |
| 8 | SYS | D8 | G13 | 35 mm | 22-24 AWG | SYS: Q2 D a R9 |
| 9 | SYS | G13 | N14 | 35 mm | 22-24 AWG | SYS: R9 a IN+ del MT3608 |
| 10 | +3V3 | A23 | B20 | 25 mm | 26-30 AWG | 3V3: J1-2 a la barra |
| 11 | +3V3 | H20 | R18 | 45 mm | 26-30 AWG | 3V3: barra al VCC del CO |
| 12 | +3V3 | R18 | Q24 | 35 mm | 26-30 AWG | 3V3: CO al VDD del micrófono |
| 13 | +3V3 | E20 | J32 | 70 mm | 26-30 AWG | 3V3: barra a la mano (Q3, R3 y OLED) |
| 14 | +3V3 | F32 | A28 | 40 mm | 26-30 AWG | 3V3: OLED al VIN del MLX |
| 15 | GND | Q14 | Q19 | 30 mm | 22-24 AWG | GND: MT3608 a los sensores |
| 16 | GND | I18 | G37 | 90 mm | 22-24 AWG | GND: barra a la barra de la mano |
| 17 | I2C_SCL | A10 | F33 | 125 mm | 26-30 AWG | SCL: J1-15 GPIO9 a la OLED |
| 18 | I2C_SCL | F33 | C28 | 35 mm | 26-30 AWG | SCL: OLED al MLX |
| 19 | I2C_SDA | A13 | F34 | 120 mm | 26-30 AWG | SDA: J1-12 GPIO8 a la OLED |
| 20 | I2C_SDA | F34 | D28 | 35 mm | 26-30 AWG | SDA: OLED al MLX |
| 21 | BZ_B | E14 | J31 | 90 mm | 26-30 AWG | BZ_B: R2 a la base de Q3 |
| 22 | LED_RA | E17 | B34 | 105 mm | 26-30 AWG | LED R: R6 al LED |
| 23 | LED_GA | E16 | B36 | 120 mm | 26-30 AWG | LED G: R7 al LED |
| 24 | LED_BA | E15 | B37 | 130 mm | 26-30 AWG | LED B: R8 al LED |
| 25 | BTN_UP | A20 | B43 | 150 mm | 26-30 AWG | SUBIR: J1-5 GPIO5 a SW1 |
| 26 | BTN_OK | A18 | H43 | 140 mm | 26-30 AWG | OK: J1-7 GPIO7 a SW2 |
| 27 | BTN_DOWN | A19 | N43 | 115 mm | 26-30 AWG | BAJAR: J1-6 GPIO6 a SW3 |
| 28 | CO_OUT | A21 | Q17 | 70 mm | 26-30 AWG | CO: J1-4 GPIO4 al pin A (por C5) |
| 29 | VBAT_SENSE | H17 | J21 | 30 mm | 26-30 AWG | Medición: nodo R9/R10 a J3-4 GPIO1 |
| 30 | MIC_WS | J19 | N24 | 40 mm | 26-30 AWG | MIC WS: J3-6 GPIO42 |
| 31 | MIC_SCK | J18 | N25 | 45 mm | 26-30 AWG | MIC SCK: J3-7 GPIO41 |
| 32 | MIC_SD | J17 | Q25 | 55 mm | 26-30 AWG | MIC SD: J3-8 GPIO40 |
| 33 | BOOST | pad del módulo | L2 | 25 mm | 22-24 AWG | BOOST: OUT+ del MT3608 al agujero |
