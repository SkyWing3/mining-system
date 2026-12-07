# Lista de compras: manilla minera v2

Para **una** manilla. De los SMD pequeños conviene comprar unos cuantos de
repuesto, porque se pierden al soldar. 0805 = 2,0 × 1,25 mm.

## Lo que ya tienes

| Cant. | Módulo | Va en |
| --- | --- | --- |
| 1 | ESP32-S3-DevKitC-1 (oficial o clon tipo YD-ESP32-S3) | J1 + J3 (cara superior) |
| 1 | OLED 0,96" SSD1306 I2C, 4 pines GND-VCC-SCL-SDA | J2 |
| 1 | GY-906 MLX90614 | J4 |
| 1 | DFRobot SEN0564 (CO) | J5 |
| 1 | INMP441 | J6 + J7 |
| 1 | LiPo 3,7 V 1200 mAh, 55 × 27 × 9 mm, enchufe JST rojo | J8 (cara inferior) |

## Módulos de energía

| Cant. | Módulo | Notas |
| --- | --- | --- |
| 1 | Cargador **TP4056 micro-USB con protección** (placa 03962A, 6 pads: IN+ IN- B+ B- OUT+ OUT-), 26,2 × 17,2 mm | Verificar los pads con la impresión 1:1 antes de fabricar |
| 1 | Elevador **MT3608** ajustable de 2 A, 37,2 × 17,3 mm, 4 pads VIN+ VIN- VOUT+ VOUT- | Ajustar a 5,2 V antes de enchufar la DevKitC |

## Semiconductores (soldados en la placa)

| Cant. | Componente | Encapsulado | Referencias | Notas |
| --- | --- | --- | --- | --- |
| 2 | AO3401A (MOSFET P) | SOT-23 | Q1, Q2 | Marcado "A19T". Protección contra inversión y encendido |
| 1 | AO3400A (MOSFET N) | SOT-23 | Q4 | Marcado "A09T". Motor |
| 1 | MMBT3906 (PNP) | SOT-23 | Q3 | Marcado "2A". Buzzer; sirve el S8550 SMD (2TY) |
| 1 | SS14 (Schottky 1 A) | SMA | D2 | Salida de 5 V |
| 2 | 1N4148W | SOD-123 | D3, D4 | Antirrebote del buzzer y del motor |
| 1 | LED RGB 5 mm **cátodo común**, 4 patas | THT | D1 | Orden R-K-G-B (la pata larga es el cátodo) |

## Pasivos

| Cant. | Valor | Encapsulado | Referencias |
| --- | --- | --- | --- |
| 2 | 47 Ω | 0805 | R7, R8 (verde, azul) |
| 1 | 100 Ω | 0805 | R4 |
| 1 | 120 Ω | 0805 | R6 (rojo) |
| 1 | 1 kΩ | 0805 | R2 |
| 1 | 10 kΩ | 0805 | R3 |
| 4 | 100 kΩ | 0805 | R1, R5, R9, R10 |
| 4 | 100 nF | 0805 | C3, C4, C5, C6 |
| 1 | 220 µF 10 V electrolítico SMD, Ø 6,3 × 5,4 mm | CP_Elec_6.3x5.4 | C1 (5 V) |
| 1 | 220 µF 6,3 V electrolítico SMD, Ø 6,3 × 5,4 mm | CP_Elec_6.3x5.4 | C2 (3,3 V) |

## Interfaz y conectores

| Cant. | Componente | Referencias | Notas |
| --- | --- | --- | --- |
| 3 | Pulsador táctil **12 × 12 mm**, 4 patas, altura 7,3 mm | SW1-SW3 | Con capuchón redondo de 12 mm (tipo A24). Grandes, para usar con guantes |
| 1 | Interruptor deslizante en ángulo C&K **OS102011MA1Q** (SPDT, paso 2 mm) | SW4 | La palanca sale por el borde del codo |
| 1 | Buzzer **activo** 3 V (sirve 3-5 V), Ø 12 mm, patas a 7,6 mm, ≤ 9,5 mm de alto | BZ1 | Va bajo la OLED |
| 1 | Motor vibrador de moneda 3 V, Ø 10 × 2,7 mm, con adhesivo | M1 | Cara inferior; dos cables soldados en M1 |
| 2 | Tira hembra 1 × 22, paso 2,54 mm, 8,5 mm de alto | J1, J3 | En J3 se suelda en **una** sola fila: la que calce con tu DevKitC |
| 2 | Tira hembra 1 × 4, 8,5 mm de alto | J2, J4 | |
| 3 | Tira hembra 1 × 3, 8,5 mm de alto | J5, J6, J7 | |
| 1 | Tira macho 1 × 2 **en ángulo** (90°), paso 2,54 mm | J8 | El enchufe rojo de la batería calza en ella |
| 10 | Pines macho rectos sueltos (de una tira 1 × 40) | — | Para montar el TP4056 (6) y el MT3608 (4) sobre sus pads |

## Montaje

| Cant. | Componente | Notas |
| --- | --- | --- |
| 1 | Espuma de doble contacto de 2 mm, ~55 × 27 mm | Pega y aísla la batería bajo la placa |
| 2 | Correa de velcro de 20-25 mm de ancho, ~25 cm | Pasan por las 4 ranuras |
| 2 | Separadores M2 de ~11 mm + tornillos M2 (opcional) | H1/H2: apoyan el borde inferior de la OLED |
