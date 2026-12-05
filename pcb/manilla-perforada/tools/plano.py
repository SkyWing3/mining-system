#!/usr/bin/env python3
"""Plano de la manilla minera v2 armada en placa perforada de doble cara (paso 2,54 mm).

Ubica cada componente en un agujero, define los puentes de estaño y los cables, y
comprueba que las conexiones resultantes son exactamente las del esquemático de la v2
(../manilla-v2/tools/build_schematic.py). Si todo cuadra, dibuja las dos caras a
escala 1:1 y escribe la lista de cableado:

    python3 -I tools/plano.py

Coordenadas internas: (c, r) = (columna, fila), vistas desde la cara superior.
c = 0 es la columna del lado del codo y r = 0 la fila del lado lejano (la que queda
lejos del cuerpo con la manilla en el antebrazo izquierdo). En los planos y en las
tablas se rotulan como fila A-S y columna 1-43: el agujero (c, r) es "{fila}{c + 1}".
"""
from __future__ import annotations

import ast
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2_SCHEMATIC = ROOT.parent / "manilla-v2" / "tools" / "build_schematic.py"

P = 2.54                      # paso de la placa (mm)
COLS, ROWS = 43, 19           # agujeros útiles: columnas 1-43, filas A-S
BOARD_W = (COLS + 1) * P      # la placa se corta por el centro de la columna 0 y de la 44 (y de las filas)
BOARD_H = (ROWS + 1) * P

Hole = tuple[int, int]
Pt = tuple[float, float]

# Paleta de la marca (PRODUCT.md): arena, tierra, carbón, vino, ciruela, más blanco y mezclas.
ARENA, TIERRA, CARBON, VINO, CIRUELA = "#dec1af", "#491a06", "#373946", "#852a3b", "#6c4b68"


def mix(color: str, t: float) -> str:
    """Mezcla un color de la paleta con blanco (t = 0 blanco, 1 el color)."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02x}{:02x}{:02x}".format(*(round(255 + (v - 255) * t) for v in (r, g, b)))


def name(h: Hole) -> str:
    c, r = h
    return f"{chr(65 + r)}{c + 1}"


# ---------------------------------------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------------------------------------

@dataclass
class Shape:
    kind: str                       # rect | circle
    a: float
    b: float
    c: float
    d: float = 0.0                  # rect: x0 y0 x1 y1 ; circle: cx cy r

    def box(self) -> tuple[float, float, float, float]:
        if self.kind == "rect":
            return min(self.a, self.c), min(self.b, self.d), max(self.a, self.c), max(self.b, self.d)
        return self.a - self.c, self.b - self.c, self.a + self.c, self.b + self.c


@dataclass
class Part:
    ref: str
    what: str                       # descripción corta para las tablas
    face: str                       # sup | inf : cara donde está el cuerpo
    pins: dict[str, Hole]
    labels: dict[str, str] = field(default_factory=dict)
    body: list[Shape] = field(default_factory=list)
    layer: str = "baja"             # baja (sobre la placa) | modulo (en zócalos, ~11 mm) | plano (módulo pegado)
    pads: dict[str, Pt] = field(default_factory=dict)   # módulos pegados: pad del módulo -> se cablea a pins[]
    title: str = ""                 # rótulo dentro del cuerpo
    height: float = 0.0             # mm sobre la placa (para lo que queda bajo los módulos)


@dataclass
class Link:
    kind: str                       # puente (alambre desnudo/estaño: une todos los agujeros que toca) | cable
    face: str                       # sup | inf
    path: list[Pt]                  # puente: agujeros vecinos; cable: extremos + puntos de paso
    net: str = ""
    num: str = ""
    note: str = ""


def holes_between(a: Hole, b: Hole) -> list[Hole]:
    (c1, r1), (c2, r2) = a, b
    if c1 != c2 and r1 != r2:
        raise ValueError(f"tramo de puente no recto: {name(a)}-{name(b)}")
    n = max(abs(c2 - c1), abs(r2 - r1))
    return [(c1 + (c2 - c1) * i // n, r1 + (r2 - r1) * i // n) for i in range(n + 1)]


def bridge_holes(path: list[Pt]) -> list[Hole]:
    pts = [(int(c), int(r)) for c, r in path]
    out: list[Hole] = []
    for a, b in zip(pts, pts[1:]):
        for h in holes_between(a, b):
            if not out or out[-1] != h:
                out.append(h)
    return out or pts


# ---------------------------------------------------------------------------------------------
# Constructores de componentes (cuerpos en unidades de agujero)
# ---------------------------------------------------------------------------------------------

def mm(v: float) -> float:
    return v / P


def axial(ref, what, pins: dict[str, Hole], length, dia, labels=None, title="", height=3.0) -> Part:
    (a, b) = pins.values()
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    hl, hw = mm(length) / 2, mm(dia) / 2
    if a[1] == b[1]:
        body = Shape("rect", cx - hl, cy - hw, cx + hl, cy + hw)
    else:
        body = Shape("rect", cx - hw, cy - hl, cx + hw, cy + hl)
    return Part(ref, what, "sup", pins, labels or {}, [body], title=title or ref, height=height)


def resistor(ref, value, a: Hole, b: Hole, pin_a="1", pin_b="2") -> Part:
    return axial(ref, f"Resistencia {value}", {pin_a: a, pin_b: b}, 6.3, 2.3, title=f"{ref} {value}")


def ceramic(ref, value, a: Hole, b: Hole, pin_a="1", pin_b="2", labels=None) -> Part:
    return axial(ref, f"Condensador cerámico {value}", {pin_a: a, pin_b: b}, 4.6, 2.4, labels,
                 title=ref, height=6.0)


def electrolytic_flat(ref, value, plus: Hole, minus: Hole, toward: tuple[int, int]) -> Part:
    """Electrolítico radial acostado: las patas en dos agujeros vecinos y el cuerpo hacia `toward`."""
    cx, cy = (plus[0] + minus[0]) / 2, (plus[1] + minus[1]) / 2
    half, gap, length = mm(6.3) / 2, mm(1.0), mm(11.5)
    dx, dy = toward
    if dx == 0:
        y0 = cy + dy * gap
        y1 = y0 + dy * length
        body = Shape("rect", cx - half, min(y0, y1), cx + half, max(y0, y1))
    else:
        x0 = cx + dx * gap
        x1 = x0 + dx * length
        body = Shape("rect", min(x0, x1), cy - half, max(x0, x1), cy + half)
    return Part(ref, f"Electrolítico {value} (acostado)", "sup", {"1": plus, "2": minus}, {"1": "+", "2": "−"},
                [body], title=f"{ref} {value}", height=6.5)


def inline3(ref, what, holes: list[Hole], pin_names: list[str], labels: list[str], length, depth,
            title="", height=6.0, face="sup") -> Part:
    pins = dict(zip(pin_names, holes))
    cx = sum(h[0] for h in holes) / 3
    cy = sum(h[1] for h in holes) / 3
    hl, hd = mm(length) / 2, mm(depth) / 2
    if holes[0][1] == holes[-1][1]:
        body = Shape("rect", cx - hl, cy - hd, cx + hl, cy + hd)
    else:
        body = Shape("rect", cx - hd, cy - hl, cx + hd, cy + hl)
    return Part(ref, what, face, pins, dict(zip(pin_names, labels)), [body], title=title or ref, height=height)


def header(ref, what, holes: list[Hole], labels: list[str], layer="baja", height=8.5, title="") -> Part:
    pins = {str(i + 1): h for i, h in enumerate(holes)}
    cs = [h[0] for h in holes]
    rs = [h[1] for h in holes]
    body = Shape("rect", min(cs) - 0.5, min(rs) - 0.5, max(cs) + 0.5, max(rs) + 0.5)
    return Part(ref, what, "sup", pins, dict(zip(pins, labels)), [body], layer, title=title or ref, height=height)


def button(ref, label, row: int) -> Part:
    """Pulsador 12 x 12: patas en las columnas 38 y 43, filas `row` y `row + 2`.

    Las patas a 12,5 mm (misma fila) están unidas por dentro; el botón une una fila con la otra.
    Se cablean solo dos patas en diagonal, así no importa cómo esté unido por dentro.
    """
    pins = {"1a": (37, row), "1b": (42, row), "2a": (37, row + 2), "2b": (42, row + 2)}
    half = mm(12) / 2
    body = Shape("rect", 39.5 - half, row + 1 - half, 39.5 + half, row + 1 + half)
    return Part(ref, f"Pulsador 12 × 12 mm ({label})", "sup", pins,
                {"1b": "señal", "2a": "GND"}, [body], title=f"{ref} {label}", height=12.0)


# ---------------------------------------------------------------------------------------------
# Ubicación
# ---------------------------------------------------------------------------------------------

def j_pin(n: int) -> int:
    """Columna del pin n de las tiras de la DevKitC (pin 1 en el extremo de la antena)."""
    return 24 - n


DEVKIT_J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11",
             "12", "13", "14", "5V", "GND"]
DEVKIT_J3 = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47",
             "21", "20", "19", "GND", "GND"]


def build_parts() -> list[Part]:
    parts: list[Part] = []
    add = parts.append

    # --- DevKitC (enchufada en dos tiras hembra de 22) ---------------------------------------
    add(header("J1", "Tira hembra 1 × 22 (DevKitC J1)", [(j_pin(n), 0) for n in range(1, 23)],
               [f"{n}·{DEVKIT_J1[n - 1]}" for n in range(1, 23)]))
    add(header("J3", "Tira hembra 1 × 22 (DevKitC J3)", [(j_pin(n), 9) for n in range(1, 23)],
               [f"{n}·{DEVKIT_J3[n - 1]}" for n in range(1, 23)]))
    add(Part("U1", "ESP32-S3-DevKitC-1 (enchufada)", "sup", {}, body=[Shape("rect", -1.15, -0.5, 23.87, 9.5)],
             layer="modulo", title="ESP32-S3 DevKitC-1 (J1 en fila A, J3 en fila J)"))

    # --- Energía, bajo la DevKitC en el extremo del codo ---------------------------------------
    add(Part("SW4", "Interruptor deslizante SPDT en ángulo", "sup", {"1": (0, 2), "2": (0, 3), "3": (0, 4)},
             {"1": "GND", "2": "común", "3": "libre"}, [Shape("rect", -1.4, 1.35, 0.45, 4.65)], title="SW4", height=5))
    add(electrolytic_flat("C1", "220 µF", (3, 1), (2, 1), (0, 1)))
    add(inline3("Q2", "AO3401A en adaptador SOT-23", [(5, 3), (6, 3), (7, 3)], ["1", "2", "3"], ["G", "S", "D"],
                7.6, 2.6, title="Q2", height=7.5))
    add(resistor("R1", "100k", (6, 4), (6, 7)))
    add(axial("D2", "Diodo Schottky 1N5819", {"1": (1, 6), "2": (1, 10)}, 5.2, 2.6, {"1": "K", "2": "A"},
              title="D2"))
    # Motor: transistor NPN con base por R4 y R5 a GND; diodo y condensador en paralelo con el motor.
    add(resistor("R4", "1k", (8, 1), (8, 4)))
    add(inline3("Q4", "Transistor NPN 2N2222A (TO-92)", [(7, 5), (8, 5), (9, 5)], ["2", "1", "3"],
                ["E", "B", "C"], 4.8, 3.6, title="Q4", height=7.0))
    add(resistor("R5", "100k", (8, 7), (11, 7)))
    add(axial("D4", "Diodo 1N4148", {"1": (12, 4), "2": (9, 4)}, 4.0, 1.9, {"1": "K", "2": "A"}, title="D4"))
    add(ceramic("C4", "100 nF", (12, 3), (9, 3)))
    # Resistencias en serie con los GPIO, cada una justo debajo de su pin de J1.
    add(resistor("R2", "1k", (13, 1), (13, 4)))
    add(resistor("R8", "47", (14, 1), (14, 4)))
    add(resistor("R7", "47", (15, 1), (15, 4)))
    add(resistor("R6", "120", (16, 1), (16, 4)))
    # Medición de batería (SYS / 2 al GPIO1).
    add(resistor("R9", "100k", (12, 6), (15, 6)))
    add(resistor("R10", "100k", (15, 7), (12, 7)))
    add(ceramic("C6", "100 nF", (16, 7), (16, 8)))
    # 3V3: electrolítico y cerámico junto a la barra de 3V3.
    add(electrolytic_flat("C2", "220 µF", (19, 6), (18, 6), (0, -1)))
    add(ceramic("C3", "100 nF", (19, 7), (18, 7)))

    # --- Franja cercana, lado del codo: elevador pegado arriba, cargador pegado abajo ------------
    # MT3608 girado: salida (OUT) hacia el codo, entrada (IN) hacia la mano, "+" hacia la DevKitC.
    add(Part("MT3608", "Módulo elevador MT3608", "sup", {"VOUT+": (1, 11), "VIN+": (13, 13), "VIN-": (13, 16)},
             {"VOUT+": "OUT+", "VIN+": "IN+", "VIN-": "IN−"}, [Shape("rect", -0.5, 11.3, 14.15, 18.1)], "plano",
             pads={"VOUT+": (0.64, 13.19), "VIN+": (13.0, 13.35), "VIN-": (13.0, 16.42), "VOUT-": (0.64, 16.26)},
             title="MT3608 · OUT al codo, IN a la mano", height=10))
    add(Part("TP4056", "Módulo cargador TP4056 con protección (03962A)", "inf",
             {"OUT-": (10, 12), "B-": (10, 14), "B+": (10, 17)}, {"OUT-": "OUT−", "B-": "B−", "B+": "B+"},
             [Shape("rect", -1.2, 11.8, 9.13, 18.55)], "plano",
             pads={"OUT-": (8.52, 12.35), "B-": (8.52, 13.6), "B+": (8.52, 16.75), "OUT+": (8.52, 18.0)},
             title="TP4056 · micro-USB al codo", height=5))

    # --- Sensores de la franja cercana (enchufados) --------------------------------------------
    add(header("J5", "Tira hembra 1 × 3 (SEN0564)", [(16, 17), (17, 17), (18, 17)], ["A", "VCC", "GND"]))
    add(Part("U5", "SEN0564 (enchufado)", "sup", {}, body=[Shape("rect", 14.44, 12.38, 19.56, 17.5)],
             layer="modulo", title="CO SEN0564"))
    add(ceramic("C5", "100 nF", (16, 16), (18, 16)))
    add(header("J6", "Tira hembra 1 × 3 (INMP441)", [(22, 13), (23, 13), (24, 13)], ["L/R", "WS", "SCK"]))
    add(header("J7", "Tira hembra 1 × 3 (INMP441)", [(22, 16), (23, 16), (24, 16)], ["GND", "VDD", "SD"]))
    add(Part("U6", "INMP441 (enchufado, chip arriba)", "sup", {}, body=[Shape("circle", 23, 14.5, 2.76)],
             layer="modulo", title="MIC"))

    # --- Extremo de la mano: MLX, LED, pantalla y botones --------------------------------------
    add(header("J4", "Tira hembra 1 × 4 (GY-906)", [(27, 0), (27, 1), (27, 2), (27, 3)],
               ["VIN", "GND", "SCL", "SDA"]))
    add(Part("U4", "GY-906 MLX90614 (enchufado)", "sup", {}, body=[Shape("rect", 26.5, -0.76, 33.0, 3.76)],
             layer="modulo", title="MLX90614"))
    add(Part("D1", "LED RGB 5 mm cátodo común", "sup", {"1": (33, 1), "2": (34, 1), "3": (35, 1), "4": (36, 1)},
             {"1": "R", "2": "K", "3": "G", "4": "B"}, [Shape("circle", 34.5, 1.0, 1.14)], title="D1",
             height=14))
    add(header("J2", "Tira hembra 1 × 4 (OLED)", [(30, 5), (31, 5), (32, 5), (33, 5)],
               ["GND", "VCC", "SCL", "SDA"]))
    add(Part("U2", "OLED 0,96\" (enchufada)", "sup", {}, body=[Shape("rect", 26.13, 4.33, 36.87, 15.08)],
             layer="modulo", title="OLED 0,96\""))
    add(button("SW1", "SUBIR", 1))
    add(button("SW2", "OK", 7))
    add(button("SW3", "BAJAR", 13))
    # Buzzer bajo la pantalla: PNP en el lado alto (activo en bajo), R3 mantiene la base en 3V3.
    add(inline3("Q3", "Transistor PNP 2N3906 (TO-92)", [(29, 7), (30, 7), (31, 7)], ["3", "1", "2"],
                ["C", "B", "E"], 4.8, 3.6, title="Q3", height=7.0))
    add(resistor("R3", "10k", (33, 9), (30, 9)))
    add(Part("BZ1", "Buzzer activo 3 V, Ø 12 mm", "sup", {"1": (29, 12), "2": (32, 12)}, {"1": "+", "2": "−"},
             [Shape("circle", 30.5, 12, mm(12) / 2)], title="BZ1", height=9.5))
    add(axial("D3", "Diodo 1N4148", {"1": (29, 15), "2": (32, 15)}, 4.0, 1.9, {"1": "K", "2": "A"}, title="D3"))
    # Batería: conector y protección contra inversión en el borde cercano, fuera de los módulos.
    add(inline3("Q1", "AO3401A en adaptador SOT-23", [(27, 17), (28, 17), (29, 17)], ["1", "2", "3"],
                ["G", "S", "D"], 7.6, 2.6, title="Q1", height=7.5))
    add(header("J8", "Tira macho 1 × 2 recta (batería)", [(28, 18), (27, 18)], ["+ROJO", "−NEGRO"], height=8.5))

    # --- Cara inferior ------------------------------------------------------------------------
    add(Part("M1", "Motor vibrador de moneda Ø 10 mm", "inf", {"1": (12, 2), "2": (9, 2)}, {"1": "+", "2": "−"},
             [Shape("circle", 4.0, 5.5, mm(10) / 2)], "plano", title="M1", height=2.7))
    add(Part("BAT", "LiPo 1200 mAh 55 × 27 × 9 mm", "inf", {}, body=[Shape("rect", 21.0, 2.9, 42.65, 13.53)],
             layer="plano", title="Batería LiPo · espuma 2 mm"))
    return parts


# ---------------------------------------------------------------------------------------------
# Puentes y cables
# ---------------------------------------------------------------------------------------------

def build_links() -> list[Link]:
    L: list[Link] = []

    def pu(*pts: Pt, face="inf", note=""):
        L.append(Link("puente", face, [(float(c), float(r)) for c, r in pts], note=note))

    def ca(*pts: Pt, face="inf", note=""):
        L.append(Link("cable", face, [(float(c), float(r)) for c, r in pts], note=note))

    # ---------- puentes: zona de energía y motor (bajo la DevKitC) ----------
    pu((2, 0), (2, 1), note="J1-22 GND a C1 −")
    pu((0, 2), (1, 2), (1, 1), (2, 1), note="SW4 GND a C1 − (así J1-22 queda a GND sin la DevKitC)")
    pu((3, 0), (3, 1), note="J1-21 5V a C1 +")
    pu((0, 3), (5, 3), (5, 7), (6, 7), note="SW4 común, Q2 G y R1: PWR_EN")
    pu((6, 3), (6, 4), note="Q2 S a R1: VBAT")
    pu((1, 10), (1, 11), note="D2 A al cable del MT3608")
    pu((8, 0), (8, 1), note="J1-16 GPIO10 a R4")
    pu((8, 4), (8, 7), note="R4, base de Q4 y R5")
    pu((7, 5), (7, 8), note="emisor de Q4 a la barra GND")
    pu((11, 7), (11, 8), note="R5 a la barra GND")
    pu((9, 2), (9, 5), note="motor −, C4, D4 A y colector de Q4")
    pu((12, 2), (12, 4), note="motor +, C4 y D4 K (3V3)")
    pu((12, 4), (12, 5), (19, 5), note="3V3 del motor a la barra (fila F)")
    for col, what in ((13, "J1-11 GPIO18 a R2"), (14, "J1-10 GPIO17 a R8"), (15, "J1-9 GPIO16 a R7"),
                      (16, "J1-8 GPIO15 a R6")):
        pu((col, 0), (col, 1), note=what)
    pu((15, 6), (15, 7), (16, 7), note="nodo de medición: R9, R10 y C6")
    pu((12, 7), (12, 8), note="R10 a la barra GND")
    pu((0, 8), (18, 8), note="barra GND (fila I)")
    pu((2, 8), (2, 9), note="J3-22 GND a la barra")
    pu((3, 8), (3, 9), note="J3-21 GND a la barra")
    pu((19, 1), (19, 7), note="barra 3V3 (columna 20)")
    pu((18, 6), (18, 8), note="C2 − y C3 a la barra GND")
    # ---------- puentes: sensores de la franja cercana ----------
    pu((16, 16), (16, 17), note="C5 al pin A del CO")
    pu((18, 17), (18, 16), (22, 16), (22, 13), note="GND del CO, C5, GND y L/R del micrófono")
    # ---------- puentes: extremo de la mano ----------
    pu((27, 1), (26, 1), (26, 4), (36, 4), note="barra GND de la mano (fila E) desde el GND del MLX")
    pu((30, 5), (30, 4), note="GND de la OLED")
    pu((34, 1), (34, 4), note="cátodo del LED")
    pu((36, 3), (36, 15), note="barra GND junto a los botones (columna 37)")
    pu((37, 3), (36, 3), note="SW1 GND")
    pu((37, 9), (36, 9), note="SW2 GND")
    pu((37, 15), (36, 15), note="SW3 GND")
    pu((32, 12), (36, 12), note="buzzer − a GND")
    pu((32, 12), (32, 15), note="D3 A a GND")
    pu((31, 5), (31, 9), (33, 9), note="3V3: VCC de la OLED, emisor de Q3 y R3")
    pu((30, 7), (30, 9), note="base de Q3 a R3")
    pu((29, 7), (29, 15), note="colector de Q3, buzzer + y D3 K")
    pu((27, 17), (27, 18), note="Q1 G a batería −")
    pu((28, 18), (29, 18), (29, 17), note="batería + a Q1 D")

    # ---------- cables (aislados): solo los extremos; route_cables() calcula el recorrido ----------
    # Energía (cable de 22-24 AWG).
    ca((10, 17), (6, 3), note="VBAT: B+ del TP4056 a Q2 S")
    ca((28, 17), (10, 17), note="VBAT: Q1 S a B+ del TP4056")
    ca((27, 18), (10, 14), note="BAT_N: batería − a B− del TP4056")
    ca((10, 12), (10, 8), note="GND: OUT− del TP4056 a la barra")
    ca((13, 16), (10, 12), note="GND: IN− del MT3608 a OUT− del TP4056")
    ca((0, 2), (0, 8), note="GND: SW4 a la barra")
    ca((1, 6), (3, 1), note="5V: D2 K a C1 + (J1-21)")
    ca((7, 3), (12, 6), note="SYS: Q2 D a R9")
    ca((12, 6), (13, 13), note="SYS: R9 a IN+ del MT3608")
    ca((22, 0), (19, 1), note="3V3: J1-2 a la barra")
    # Alimentación de los sensores y de la mano.
    ca((19, 7), (17, 17), note="3V3: barra al VCC del CO")
    ca((17, 17), (23, 16), note="3V3: CO al VDD del micrófono")
    ca((19, 4), (31, 9), note="3V3: barra a la mano (Q3, R3 y OLED)")
    ca((31, 5), (27, 0), note="3V3: OLED al VIN del MLX")
    ca((13, 16), (18, 16), note="GND: MT3608 a los sensores")
    ca((17, 8), (36, 6), note="GND: barra a la barra de la mano")
    # Señales hacia la mano.
    ca((9, 0), (32, 5), note="SCL: J1-15 GPIO9 a la OLED")
    ca((32, 5), (27, 2), note="SCL: OLED al MLX")
    ca((12, 0), (33, 5), note="SDA: J1-12 GPIO8 a la OLED")
    ca((33, 5), (27, 3), note="SDA: OLED al MLX")
    ca((13, 4), (30, 9), note="BZ_B: R2 a la base de Q3")
    ca((16, 4), (33, 1), note="LED R: R6 al LED")
    ca((15, 4), (35, 1), note="LED G: R7 al LED")
    ca((14, 4), (36, 1), note="LED B: R8 al LED")
    ca((19, 0), (42, 1), note="SUBIR: J1-5 GPIO5 a SW1")
    ca((17, 0), (42, 7), note="OK: J1-7 GPIO7 a SW2")
    ca((18, 0), (42, 13), note="BAJAR: J1-6 GPIO6 a SW3")
    # Señales de los sensores de la franja cercana.
    ca((20, 0), (16, 16), note="CO: J1-4 GPIO4 al pin A (por C5)")
    ca((16, 7), (20, 9), note="Medición: nodo R9/R10 a J3-4 GPIO1")
    ca((18, 9), (23, 13), note="MIC WS: J3-6 GPIO42")
    ca((17, 9), (24, 13), note="MIC SCK: J3-7 GPIO41")
    ca((16, 9), (24, 16), note="MIC SD: J3-8 GPIO40")
    # El elevador está arriba y su OUT+ queda sobre el cargador: un cable corto por encima de su borde.
    ca((0.64, 13.19), (0.8, 11.6), (1, 11), face="sup", note="BOOST: OUT+ del MT3608 al agujero")
    return L


# ---------------------------------------------------------------------------------------------
# Netlist esperada (la de la v2) y comprobaciones
# ---------------------------------------------------------------------------------------------

V2_TO_PERF = {"TP3": ("TP4056", "OUT+"), "TP4": ("TP4056", "B+"), "TP5": ("TP4056", "B-"),
              "TP6": ("TP4056", "OUT-"), "TP7": ("MT3608", "VIN+"), "TP8": ("MT3608", "VIN-"),
              "TP9": ("MT3608", "VOUT+"), "TP10": ("MT3608", "VOUT-")}
BUTTONS = {"SW1", "SW2", "SW3"}

# Uniones internas de los módulos (no hay que cablearlas).
INTERNAL = [
    [("TP4056", "B+"), ("TP4056", "OUT+")],              # el 03962A protege por el negativo
    [("MT3608", "VIN-"), ("MT3608", "VOUT-")],
    *[[(sw, "1a"), (sw, "1b")] for sw in sorted(BUTTONS)],
    *[[(sw, "2a"), (sw, "2b")] for sw in sorted(BUTTONS)],
]
DEVKIT_INTERNAL = [[("J1", "22"), ("J3", "1"), ("J3", "21"), ("J3", "22")], [("J1", "1"), ("J1", "2")]]


def v2_nets() -> dict[str, list[tuple[str, str]]]:
    tree = ast.parse(V2_SCHEMATIC.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "NETS" for t in node.targets):
            code = compile(ast.Expression(node.value), str(V2_SCHEMATIC), "eval")

            def j3(pin: int) -> list[tuple[str, str]]:
                return [("J3", str(2 * pin)), ("J3", str(2 * pin - 1))]

            return eval(code, {"__builtins__": {}, "j3": j3})  # noqa: S307 (archivo propio del repo)
    raise SystemExit(f"No encontré NETS en {V2_SCHEMATIC}")


def expected_nets() -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    for net, pins in v2_nets().items():
        for ref, pin in pins:
            if ref == "J3":
                if int(pin) % 2:          # fila del clon ancho: misma señal que la fila oficial
                    continue
                key = ("J3", str(int(pin) // 2))
                out[key] = net
            elif ref in V2_TO_PERF:
                out[V2_TO_PERF[ref]] = net
            elif ref in BUTTONS:
                for leg in ("a", "b"):
                    out[(ref, pin + leg)] = net
            else:
                out[(ref, pin)] = net
    return out


class UF:
    def __init__(self) -> None:
        self.p: dict = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b) -> None:
        self.p[self.find(a)] = self.find(b)


KEEPOUT = [(20.52, 0.79), (23.87, 0.79), (23.87, -0.91), (25.64, -0.91), (25.64, 10.91), (23.87, 10.91),
           (23.87, 8.27), (20.52, 8.27)]


def in_keepout(x: float, y: float) -> bool:
    inside = False
    pts = KEEPOUT
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def overlap(a: Shape, b: Shape, tol=0.06) -> bool:
    ax0, ay0, ax1, ay1 = a.box()
    bx0, by0, bx1, by1 = b.box()
    if ax1 - tol <= bx0 or bx1 - tol <= ax0 or ay1 - tol <= by0 or by1 - tol <= ay0:
        return False
    if a.kind == "circle" and b.kind == "circle":
        return math.hypot(a.a - b.a, a.b - b.b) < a.c + b.c - tol
    if a.kind == "circle" or b.kind == "circle":
        circ, rect = (a, b) if a.kind == "circle" else (b, a)
        x0, y0, x1, y1 = rect.box()
        nx, ny = min(max(circ.a, x0), x1), min(max(circ.b, y0), y1)
        return math.hypot(circ.a - nx, circ.b - ny) < circ.c - tol
    return True


def check(parts: list[Part], links: list[Link], with_devkit=True) -> tuple[list[str], dict]:
    errors: list[str] = []
    want = expected_nets()
    pin_at: dict[Hole, tuple[str, str]] = {}
    for p in parts:
        for pin, h in p.pins.items():
            c, r = h
            if not (0 <= c < COLS and 0 <= r < ROWS):
                errors.append(f"{p.ref}.{pin} fuera de la placa ({h})")
            if h in pin_at:
                errors.append(f"{name(h)}: {p.ref}.{pin} y {'.'.join(pin_at[h])} en el mismo agujero")
            pin_at[h] = (p.ref, pin)
            if in_keepout(c, r):
                errors.append(f"{p.ref}.{pin} en {name(h)}, bajo la antena")

    uf = UF()
    for p in parts:
        for pin, h in p.pins.items():
            uf.union(("pin", p.ref, pin), ("h", h))
    for group in INTERNAL + (DEVKIT_INTERNAL if with_devkit else []):
        for a, b in zip(group, group[1:]):
            uf.union(("pin",) + a, ("pin",) + b)

    used_bridge: dict[Hole, int] = {}
    for i, ln in enumerate(links):
        if ln.kind == "puente":
            hs = bridge_holes(ln.path)
            for a, b in zip(hs, hs[1:]):
                uf.union(("h", a), ("h", b))
            for h in hs:
                used_bridge[h] = i
                if in_keepout(*h):
                    errors.append(f"puente {ln.note}: {name(h)} bajo la antena")
        else:
            a, b = ln.path[0], ln.path[-1]
            ends = []
            for e in (a, b):
                if float(e[0]).is_integer() and float(e[1]).is_integer():
                    ends.append(("h", (int(e[0]), int(e[1]))))
            if ln.face == "sup" and len(ends) == 1:
                # cable de un pad de módulo a un agujero: el pad es el pin del módulo
                owner = next(p for p in parts if any(v == tuple(a) for v in p.pads.values()))
                pad = next(k for k, v in owner.pads.items() if v == tuple(a))
                ends.insert(0, ("pin", owner.ref, pad))
            if len(ends) != 2:
                errors.append(f"cable {ln.note}: extremos fuera de un agujero")
                continue
            uf.union(*ends)
            for e in ends:
                if e[0] == "h" and e[1] not in pin_at and e[1] not in used_bridge:
                    pass  # se valida abajo, cuando ya se conocen todos los puentes
            for (x1, y1), (x2, y2) in zip(ln.path, ln.path[1:]):
                for t in (i / 12 for i in range(13)):
                    if in_keepout(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t):
                        errors.append(f"cable {ln.note}: pasa bajo la antena")
                        break
    for ln in links:
        if ln.kind == "cable":
            for e in (ln.path[0], ln.path[-1]):
                if float(e[0]).is_integer() and float(e[1]).is_integer():
                    h = (int(e[0]), int(e[1]))
                    if h not in pin_at and h not in used_bridge:
                        errors.append(f"cable {ln.note}: el extremo {name(h)} no toca ningún pin ni puente")

    # Agrupar y comparar con la v2.
    groups: dict = {}
    for p in parts:
        for pin in dict.fromkeys(list(p.pins) + list(p.pads)):
            key = (p.ref, pin)
            g = uf.find(("pin", p.ref, pin))
            groups.setdefault(g, []).append(key)
    net_groups: dict[str, set] = {}
    for g, members in groups.items():
        nets = {want.get(m, "") for m in members} - {""}
        if len(nets) > 1:
            errors.append("CORTO entre " + ", ".join(sorted(nets)) + ": " +
                          ", ".join(f"{r}.{p}" for r, p in sorted(members)))
        for m in members:
            if m in want:
                net_groups.setdefault(want[m], set()).add(g)
            elif len(members) > 1 and not any(m in grp for grp in INTERNAL + DEVKIT_INTERNAL):
                errors.append(f"{m[0]}.{m[1]} debería quedar libre y está unido a "
                              + ", ".join(f"{r}.{p}" for r, p in members if (r, p) != m))
    present = {(p.ref, pin) for p in parts for pin in list(p.pins) + list(p.pads)}
    for key, net in want.items():
        if key not in present and key[0] not in ("TP1", "TP2", "H1", "H2"):
            errors.append(f"falta en el plano: {key[0]}.{key[1]} ({net})")
    if not with_devkit:
        net_groups = {}
        for g, members in groups.items():
            for m in members:
                if m in want and m[0] not in ("J1", "J3"):
                    net_groups.setdefault(want[m], set()).add(g)
    for net, gs in sorted(net_groups.items()):
        if len(gs) > 1:
            pieces = [sorted(f"{r}.{p}" for r, p in groups[g] if want.get((r, p)) == net) for g in gs]
            errors.append(f"ABIERTO {net}: " + " | ".join(", ".join(x) for x in pieces))

    # Choques físicos.
    def bodies(face: str, layers: set[str]):
        for p in parts:
            if p.face == face and p.layer in layers:
                for s in p.body:
                    yield p.ref, s
    for face, layers in (("sup", {"baja", "plano"}), ("sup", {"modulo"}), ("inf", {"plano", "baja"})):
        items = list(bodies(face, layers))
        for i, (ra, sa) in enumerate(items):
            for rb, sb in items[i + 1:]:
                if ra != rb and overlap(sa, sb):
                    errors.append(f"choque en la cara {face}: {ra} con {rb}")
    for p in parts:
        if p.layer in ("baja", "plano") and p.face == "sup":
            for s in p.body:
                x0, y0, x1, y1 = s.box()
                for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
                    if in_keepout(x, y):
                        errors.append(f"{p.ref} invade la zona de la antena")
                        break
    return errors, {"groups": groups, "uf": uf, "pin_at": pin_at}



# ---------------------------------------------------------------------------------------------
# Enrutador de cables: van por los canales entre agujeros (centros de los cuadros), sin pasar bajo
# la antena, el TP4056 ni el motor. Cada tramo admite hasta SLOTS cables, dibujados en paralelo.
# ---------------------------------------------------------------------------------------------

SLOTS = 3
SLOT_GAP = 0.17


def route_cables(parts: list[Part], links: list[Link]) -> None:
    import heapq

    blocked: set[tuple[float, float]] = set()
    xs = [i + 0.5 for i in range(-1, COLS)]
    ys = [j + 0.5 for j in range(-1, ROWS)]
    obstacles = [sh for p in parts if p.face == "inf" and p.ref in ("TP4056", "M1") for sh in p.body]
    for x in xs:
        for y in ys:
            if in_keepout(x, y):
                blocked.add((x, y))
            for sh in obstacles:
                if sh.kind == "rect":
                    x0, y0, x1, y1 = sh.box()
                    if x0 - 0.2 < x < x1 + 0.2 and y0 - 0.2 < y < y1 + 0.2:
                        blocked.add((x, y))
                elif math.hypot(x - sh.a, y - sh.b) < sh.c + 0.25:
                    blocked.add((x, y))
    use: dict[tuple, list[int]] = {}        # tramo -> slots ocupados

    def edge(a, b):
        return (a, b) if a <= b else (b, a)

    def corners(h):
        c, r = h
        return [(c + dx, r + dy) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5)
                if (c + dx, r + dy) not in blocked and -0.5 <= c + dx <= COLS - 0.5 and -0.5 <= r + dy <= ROWS - 0.5]

    cables = [ln for ln in links if ln.kind == "cable" and ln.face == "inf"]
    order = sorted(cables, key=lambda ln: math.dist(ln.path[0], ln.path[-1]))
    for ln in order:
        src = (int(ln.path[0][0]), int(ln.path[0][1]))
        dst = (int(ln.path[-1][0]), int(ln.path[-1][1]))
        goals = set(corners(dst))
        heap = []
        best = {}
        for n in corners(src):
            heapq.heappush(heap, (0.7 + math.dist(n, dst), 0.7, n, None, None))
        came = {}
        found = None
        while heap:
            f, g, n, d, prev = heapq.heappop(heap)
            key = (n, d)
            if key in best and best[key] <= g:
                continue
            best[key] = g
            came[key] = prev
            if n in goals:
                found = key
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                m = (n[0] + dx, n[1] + dy)
                if m in blocked or not (-0.5 <= m[0] <= COLS - 0.5 and -0.5 <= m[1] <= ROWS - 0.5):
                    continue
                e = edge(n, m)
                taken = len(use.get(e, []))
                if taken >= SLOTS:
                    continue
                cost = 1.0 + 0.35 * taken + (0.45 if d is not None and d != (dx, dy) else 0.0)
                heapq.heappush(heap, (g + cost + math.dist(m, dst), g + cost, m, (dx, dy), key))
        if not found:
            raise SystemExit(f"No pude trazar el cable {ln.note}")
        cells = []
        k = found
        while k is not None:
            cells.append(k[0])
            k = came[k]
        cells.reverse()
        # Un slot por tramo recto, el mismo en todo el tramo.
        runs: list[list[tuple]] = []
        for a, b in zip(cells, cells[1:]):
            horiz = a[1] == b[1]
            if runs and runs[-1][0] == horiz:
                runs[-1][1].append(edge(a, b))
            else:
                runs.append([horiz, [edge(a, b)]])
        offsets = []
        for horiz, edges in runs:
            free = [sl for sl in range(SLOTS) if all(sl not in use.get(e, []) for e in edges)]
            sl = free[0] if free else min(range(SLOTS), key=lambda q: sum(q in use.get(e, []) for e in edges))
            for e in edges:
                use.setdefault(e, []).append(sl)
            offsets.append((horiz, (sl - (SLOTS - 1) / 2) * SLOT_GAP))
        # Un punto por cuadro, corrido según el slot de los tramos que llegan y salen de él.
        run_of_step = [i for i, (_, edges) in enumerate(runs) for _ in edges]
        pts: list[Pt] = [tuple(map(float, src))]
        for i, cell in enumerate(cells):
            ox = oy = 0.0
            for ri in {run_of_step[j] for j in (i - 1, i) if 0 <= j < len(run_of_step)}:
                horiz, off = offsets[ri]
                if horiz:
                    oy = off
                else:
                    ox = off
            pts.append((cell[0] + ox, cell[1] + oy))
        pts.append(tuple(map(float, dst)))
        ln.path = pts


def length_mm(ln: Link) -> float:
    return sum(math.dist(a, b) for a, b in zip(ln.path, ln.path[1:])) * P

# ---------------------------------------------------------------------------------------------
# Dibujo
# ---------------------------------------------------------------------------------------------

POWER = {"VBAT", "BAT_IN", "BAT_N", "SYS", "BOOST", "+5V", "PWR_EN"}


def net_color(net: str) -> str:
    if net == "GND":
        return CARBON
    if net == "+3V3":
        return VINO
    if net in POWER:
        return mix(VINO, 0.62)
    return CIRUELA


def net_of_link(ln: Link, info: dict, parts: list[Part]) -> str:
    want = expected_nets()
    uf = info["uf"]
    start = ln.path[0]
    if float(start[0]).is_integer() and float(start[1]).is_integer():
        root = uf.find(("h", (int(start[0]), int(start[1]))))
    else:
        end = ln.path[-1]
        root = uf.find(("h", (int(end[0]), int(end[1]))))
    for g, members in info["groups"].items():
        if uf.find(g) == root:
            for m in members:
                if m in want:
                    return want[m]
    return ""


class Svg:
    def __init__(self, title: str, mirror: bool) -> None:
        self.mirror = mirror
        self.m = 9.0                          # margen en mm
        self.w = BOARD_W + 2 * self.m
        self.h = BOARD_H + 2 * self.m + 12
        self.out: list[str] = []
        self.title = title

    def x(self, c: float) -> float:
        v = (c + 1) * P
        return self.m + (BOARD_W - v if self.mirror else v)

    def y(self, r: float) -> float:
        return self.m + 6 + (r + 1) * P

    def add(self, s: str) -> None:
        self.out.append(s)

    def text(self, c: float, r: float, s: str, size=1.3, color=CARBON, anchor="middle", weight="normal",
             raw=False, rotate=0, halo=True) -> None:
        x, y = (c, r) if raw else (self.x(c), self.y(r))
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        h = ' paint-order="stroke" stroke="#ffffff" stroke-width="0.32" stroke-linejoin="round"' if halo else ""
        t = f' transform="rotate({rotate} {x:.2f} {y:.2f})"' if rotate else ""
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" dominant-baseline="central"{h}{t}>{s}</text>')

    def rect(self, s: Shape, stroke: str, fill: str, dash: str = "", sw=0.25, rx=0.4) -> None:
        x0, y0, x1, y1 = s.box()
        X0, X1 = sorted((self.x(x0), self.x(x1)))
        Y0, Y1 = self.y(y0), self.y(y1)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{X0:.2f}" y="{Y0:.2f}" width="{X1 - X0:.2f}" height="{Y1 - Y0:.2f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def circle(self, s: Shape, stroke: str, fill: str, dash: str = "", sw=0.25) -> None:
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<circle cx="{self.x(s.a):.2f}" cy="{self.y(s.b):.2f}" r="{s.c * P:.2f}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def shape(self, s: Shape, *a, **k) -> None:
        (self.rect if s.kind == "rect" else self.circle)(s, *a, **k)

    def poly(self, pts: list[Pt], color: str, sw: float, dash: str = "", cap="round", opacity=1.0) -> None:
        d = " ".join(f"{self.x(c):.2f},{self.y(r):.2f}" for c, r in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{sw}" '
                 f'stroke-linecap="{cap}" stroke-linejoin="round" opacity="{opacity}"{da}/>')

    def board(self) -> None:
        self.add(f'<rect x="{self.m}" y="{self.m + 6}" width="{BOARD_W:.2f}" height="{BOARD_H:.2f}" rx="0.6" '
                 f'fill="{mix(ARENA, 0.28)}" stroke="{TIERRA}" stroke-width="0.35"/>')
        for c in range(COLS):
            for r in range(ROWS):
                self.add(f'<circle cx="{self.x(c):.2f}" cy="{self.y(r):.2f}" r="0.78" fill="{mix(ARENA, 0.75)}"/>'
                         f'<circle cx="{self.x(c):.2f}" cy="{self.y(r):.2f}" r="0.38" fill="#ffffff"/>')
        for c in range(COLS):
            if c % 2 == 0 or c in (COLS - 1,):
                self.text(c, -1.75, str(c + 1), size=1.25, color=TIERRA)
                self.text(c, ROWS + 0.75, str(c + 1), size=1.25, color=TIERRA)
        for r in range(ROWS):
            left = -2.2 if not self.mirror else COLS + 1.2
            right = COLS + 1.2 if not self.mirror else -2.2
            self.text(left, r, chr(65 + r), size=1.3, color=TIERRA, weight="bold")
            self.text(right, r, chr(65 + r), size=1.3, color=TIERRA, weight="bold")
        # Rótulos de los extremos.
        elbow, hand = (self.x(-1) - 1.2, self.x(COLS) + 1.2)
        self.add(f'<text x="{elbow:.2f}" y="{self.y(ROWS / 2 - 0.5):.2f}" font-size="1.6" fill="{VINO}" '
                 f'text-anchor="middle" font-weight="bold" transform="rotate(-90 {elbow:.2f} '
                 f'{self.y(ROWS / 2 - 0.5):.2f})">CODO</text>')
        self.add(f'<text x="{hand:.2f}" y="{self.y(ROWS / 2 - 0.5):.2f}" font-size="1.6" fill="{VINO}" '
                 f'text-anchor="middle" font-weight="bold" transform="rotate(90 {hand:.2f} '
                 f'{self.y(ROWS / 2 - 0.5):.2f})">MANO</text>')

    def keepout(self) -> None:
        d = " ".join(f"{self.x(c):.2f},{self.y(r):.2f}" for c, r in KEEPOUT)
        self.add(f'<polygon points="{d}" fill="url(#hatch)" stroke="{VINO}" stroke-width="0.2" '
                 f'stroke-dasharray="0.8 0.5"/>')

    def svg(self, scale_note: str) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w:.2f}mm" height="{self.h:.2f}mm" '
                f'viewBox="0 0 {self.w:.2f} {self.h:.2f}" font-family="Helvetica, Arial, sans-serif">'
                f'<defs><pattern id="hatch" width="1.2" height="1.2" patternUnits="userSpaceOnUse" '
                f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.2" stroke="{mix(VINO, 0.45)}" '
                f'stroke-width="0.35"/></pattern></defs>'
                f'<rect width="100%" height="100%" fill="#ffffff"/>'
                f'<text x="{self.m}" y="{self.m - 1.5}" font-size="2.6" font-weight="bold" fill="{TIERRA}">'
                f'{self.title}</text>'
                f'<text x="{self.m}" y="{self.m + 1.6}" font-size="1.5" fill="{CARBON}">{scale_note}</text>')
        return head + "".join(self.out) + "</svg>\n"


MODULE_TITLE = {"U1": (8.0, 8.0, 0), "U4": (30.6, 2.3, 0), "U2": (35.05, 10.2, -90), "U6": (23, 14.5, 0)}
PAD_LABEL = {"VOUT+": "OUT+", "VOUT-": "OUT−", "VIN+": "IN+", "VIN-": "IN−", "OUT-": "OUT−", "OUT+": "OUT+",
             "B-": "B−", "B+": "B+"}


def draw_pads(s: "Svg", p: Part) -> None:
    """Pads de un módulo pegado y la pata (o cable corto) que los lleva a su agujero."""
    for pad, (x, y) in p.pads.items():
        hole = p.pins.get(pad)
        if hole and math.dist(hole, (x, y)) < 2.0:
            s.poly([(x, y), (float(hole[0]), float(hole[1]))], TIERRA, 0.35)
        if hole:
            s.add(f'<circle cx="{s.x(hole[0]):.2f}" cy="{s.y(hole[1]):.2f}" r="0.62" fill="{TIERRA}"/>')
        X, Y = s.x(x), s.y(y)
        s.add(f'<rect x="{X - 0.75:.2f}" y="{Y - 0.75:.2f}" width="1.5" height="1.5" rx="0.2" '
              f'fill="{mix(ARENA, 0.9)}" stroke="{TIERRA}" stroke-width="0.25"/>')
        right = (x < (p.body[0].box()[0] + p.body[0].box()[2]) / 2) != s.mirror
        dx = 0.42 if right else -0.42
        s.text(x + (dx if not s.mirror else -dx), y, PAD_LABEL.get(pad, pad) + ("" if hole else " (libre)"),
               size=0.85, color=TIERRA, weight="bold", anchor="start" if right else "end")


def draw_top(parts: list[Part], links: list[Link], info: dict) -> str:
    s = Svg("Manilla v2 en placa perforada · CARA SUPERIOR (componentes)", mirror=False)
    s.board()
    s.keepout()
    s.text(22.2, 4.6, "sin cobre", size=1.1, color=VINO)
    s.text(22.2, 5.5, "(antena)", size=1.1, color=VINO)
    for p in parts:
        if p.face != "sup" or p.layer != "plano":
            continue
        for sh in p.body:
            s.shape(sh, TIERRA, mix(ARENA, 0.55), sw=0.3)
        x0, y0, x1, y1 = p.body[0].box()
        s.text((x0 + x1) / 2, y1 - 0.6, p.title, size=1.35, color=TIERRA, weight="bold")
        draw_pads(s, p)
    for p in parts:
        if p.face != "sup" or p.layer != "baja":
            continue
        for sh in p.body:
            fill = "#ffffff" if p.ref[0] in "JS" else mix(CARBON, 0.12)
            s.shape(sh, CARBON, fill, sw=0.25)
    for ln in links:
        if ln.face == "sup":
            s.poly(ln.path, mix(VINO, 0.62), 0.6)
    for p in parts:
        if p.face != "sup" or p.layer != "baja":
            continue
        for pin, h in p.pins.items():
            s.add(f'<circle cx="{s.x(h[0]):.2f}" cy="{s.y(h[1]):.2f}" r="0.62" fill="{TIERRA}"/>')
    # Rótulos de componentes (después de los cuerpos para que se lean).
    for p in parts:
        if p.face != "sup" or p.layer != "baja":
            continue
        x0, y0, x1, y1 = p.body[0].box()
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if p.ref in ("J1", "J3"):
            continue
        vertical = (y1 - y0) > (x1 - x0) * 1.4
        size = 1.0 if p.ref[0] in "RCD" else 1.15
        if vertical:
            X, Y = s.x(cx), s.y(cy)
            s.add(f'<text x="{X:.2f}" y="{Y:.2f}" font-size="{size}" fill="{CARBON}" text-anchor="middle" '
                  f'dominant-baseline="central" transform="rotate(-90 {X:.2f} {Y:.2f})">{p.title}</text>')
        else:
            s.text(cx, cy, p.title, size=size)
        one_col = len({h[0] for h in p.pins.values()}) == 1 and len(p.pins) > 1
        for pin, h in p.pins.items():
            lab = p.labels.get(pin)
            if not lab or p.ref in ("J1", "J3"):
                continue
            if p.ref == "J8":
                s.text(h[0] + (0.42 if pin == "1" else -0.42), h[1] + 0.02, lab, size=0.7, color=VINO,
                       weight="bold", anchor="start" if pin == "1" else "end")
            elif p.ref in ("J2", "J5"):
                s.text(h[0], h[1] + 0.62, lab, size=0.75, color=VINO, weight="bold")
            elif one_col and p.ref != "D2":
                s.text(h[0] + 0.45, h[1], lab, size=0.75, color=VINO, weight="bold", anchor="start")
            else:
                s.text(h[0], h[1] - 0.62, lab, size=0.75, color=VINO, weight="bold")
    for ref in ("J1", "J3"):
        p = next(q for q in parts if q.ref == ref)
        for pin, h in p.pins.items():
            lab = p.labels[pin].split("·")[1]
            dy = -0.95 if ref == "J1" else 0.95
            if ref == "J1":
                s.text(h[0], -1.05 + 0.0, lab, size=0.7, color=VINO, weight="bold")
            else:
                s.text(h[0], h[1] + dy, lab, size=0.7, color=VINO, weight="bold")
    s.text(1.35, -1.05, "J1", size=0.9, weight="bold", anchor="end")
    s.text(1.65, 9.95, "J3", size=0.9, weight="bold", anchor="end")
    for p in parts:
        if p.face != "sup" or p.layer != "modulo":
            continue
        for sh in p.body:
            s.shape(sh, CIRUELA, "none", dash="1.2 0.6", sw=0.3)
        x0, y0, x1, y1 = p.body[0].box()
        tx, ty, rot = MODULE_TITLE.get(p.ref, ((x0 + x1) / 2, y0 + 0.75, 0))
        s.text(tx, ty, p.title, size=1.05, color=CIRUELA, weight="bold", rotate=rot)
    for ln in links:
        if ln.kind == "cable" and ln.face == "sup":
            (mx, my) = ln.path[1]
            s.add(f'<circle cx="{s.x(mx):.2f}" cy="{s.y(my):.2f}" r="0.9" fill="#ffffff" '
                  f'stroke="{mix(VINO, 0.62)}" stroke-width="0.22"/>')
            s.text(mx, my, ln.num, size=0.9, color=VINO, weight="bold", halo=False)
    s.text(-0.5, ROWS + 2.3, "Línea discontinua: módulo enchufado (~11 mm arriba). Rayado: sin cobre ni piezas "
           "bajo la antena. Puntos oscuros: patas soldadas.", size=1.3, anchor="start")
    return s.svg("Imprimir al 100 % · 1 cuadro = 2,54 mm")


def draw_bottom(parts: list[Part], links: list[Link], info: dict) -> str:
    s = Svg("Manilla v2 en placa perforada · CARA INFERIOR (puentes y cables, vista desde abajo)", mirror=True)
    s.board()
    s.keepout()
    for p in parts:
        if p.face == "inf":
            for sh in p.body:
                s.shape(sh, TIERRA, "none", dash="1.0 0.5", sw=0.3)
            x0, y0, x1, y1 = p.body[0].box()
            ty = {"BAT": y1 - 0.7, "TP4056": (y0 + y1) / 2 + 0.3, "M1": y1 + 0.6}.get(p.ref, y0 + 0.6)
            s.text((x0 + x1) / 2, ty, p.title, size=1.2, color=TIERRA, weight="bold")
            draw_pads(s, p)
    for p in parts:
        for pin, h in p.pins.items():
            if p.face == "sup" or p.ref in ("M1",):
                s.add(f'<circle cx="{s.x(h[0]):.2f}" cy="{s.y(h[1]):.2f}" r="0.66" fill="{mix(CARBON, 0.55)}"/>')
    for ln in links:
        if ln.kind == "puente" and ln.face == "inf":
            hs = bridge_holes(ln.path)
            pts = [(float(c), float(r)) for c, r in hs]
            s.poly(pts, net_color(ln.net), 0.95)
            s.poly(pts, "#ffffff", 0.25, opacity=0.6)
    for ln in links:
        if ln.kind == "cable" and ln.face == "inf":
            s.poly(ln.path, net_color(ln.net), 0.42)
            for e in (ln.path[0], ln.path[-1]):
                s.add(f'<circle cx="{s.x(e[0]):.2f}" cy="{s.y(e[1]):.2f}" r="0.42" fill="{net_color(ln.net)}"/>')
    for ln in links:
        if ln.kind == "cable" and ln.face == "inf":
            segs = list(zip(ln.path, ln.path[1:]))
            (a, b) = max(segs, key=lambda ab: math.hypot(ab[1][0] - ab[0][0], ab[1][1] - ab[0][1]))
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            s.add(f'<circle cx="{s.x(mx):.2f}" cy="{s.y(my):.2f}" r="0.95" fill="#ffffff" '
                  f'stroke="{net_color(ln.net)}" stroke-width="0.22"/>')
            s.text(mx, my, ln.num, size=0.95, color=net_color(ln.net), weight="bold", halo=False)
    # Leyenda
    lx, ly = -0.5, ROWS + 2.3
    items = [(CARBON, "GND"), (VINO, "3V3"), (mix(VINO, 0.62), "batería, 5 V y encendido"), (CIRUELA, "señales")]
    xx = s.x(COLS) + 0.0
    x = s.m
    for color, label in items:
        y = s.y(ly)
        s.add(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x + 4:.2f}" y2="{y:.2f}" stroke="{color}" stroke-width="0.9"/>')
        s.text(x + 5, y, label, size=1.3, anchor="start", raw=True)
        x += 8 + len(label) * 0.75
    s.text(s.m, s.y(ly + 1.1), "Trazo grueso con brillo: puente de alambre desnudo (une todos los agujeros que "
           "toca). Trazo fino numerado: cable aislado (solo une sus extremos; el recorrido es orientativo).",
           size=1.25, anchor="start", raw=True)
    s.text(s.m, s.y(ly + 1.9), "Puntos grises: patas de las piezas de la cara superior. Los números de los cables "
           "son los de cableado.md.", size=1.25, anchor="start", raw=True)
    _ = xx, lx
    return s.svg("Imprimir al 100 % · vista desde abajo: el codo queda a la DERECHA")


# ---------------------------------------------------------------------------------------------
# Tablas
# ---------------------------------------------------------------------------------------------

def wire_table(links: list[Link]) -> str:
    rows = ["| N.º | Señal | Desde | Hasta | Cortar | Calibre | Qué une |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for ln in links:
        if ln.kind != "cable":
            continue
        a, b = ln.path[0], ln.path[-1]
        fa = name((int(a[0]), int(a[1]))) if float(a[0]).is_integer() else "pad del módulo"
        fb = name((int(b[0]), int(b[1])))
        cut = 5 * math.ceil((length_mm(ln) + 15) / 5)      # recorrido + 15 mm para pelar y holgura
        gauge = "22-24 AWG" if ln.net in POWER | {"GND"} else "26-30 AWG"
        rows.append(f"| {ln.num} | {ln.net} | {fa} | {fb} | {cut} mm | {gauge} | {ln.note} |")
    return "\n".join(rows)


def bridge_table(links: list[Link]) -> str:
    rows = ["| N.º | Señal | Agujeros | Qué une |", "| --- | --- | --- | --- |"]
    for ln in links:
        if ln.kind != "puente":
            continue
        hs = bridge_holes(ln.path)
        corners = [hs[0]] + [h for i, h in enumerate(hs[1:-1], 1)
                             if (hs[i - 1][0] - h[0], hs[i - 1][1] - h[1]) != (h[0] - hs[i + 1][0], h[1] - hs[i + 1][1])]
        corners.append(hs[-1])
        rows.append(f"| {ln.num} | {ln.net} | {' → '.join(name(h) for h in corners)} | {ln.note} |")
    return "\n".join(rows)


def parts_table(parts: list[Part]) -> str:
    rows = ["| Ref. | Componente | Cara | Agujeros |", "| --- | --- | --- | --- |"]
    for p in parts:
        if not p.pins or p.ref in ("J1", "J3"):
            continue
        holes = ", ".join(f"{p.labels.get(k, k)} {name(h)}" for k, h in p.pins.items())
        cara = "superior" if p.face == "sup" else "inferior"
        rows.append(f"| {p.ref} | {p.what} | {cara} | {holes} |")
    return "\n".join(rows)


def main() -> None:
    parts = build_parts()
    links = build_links()
    route_cables(parts, links)
    errors, info = check(parts, links)
    errors_nodk, _ = check(parts, links, with_devkit=False)
    power = ("GND", "VBAT", "SYS", "BOOST", "BAT_IN", "BAT_N", "PWR_EN")
    errors += [f"sin DevKitC: {e}" for e in errors_nodk
               if e.startswith("ABIERTO") and e.split()[1].rstrip(":") in power]
    nc = nb = 0
    for ln in links:
        ln.net = net_of_link(ln, info, parts)
        if ln.kind == "cable":
            nc += 1
            ln.num = str(nc)
        else:
            nb += 1
            ln.num = f"P{nb}"
        if not ln.net:
            errors.append(f"{ln.kind} {ln.note}: no toca ninguna señal")
    if errors:
        print("\n".join(sorted(set(errors))))
        sys.exit(f"\n{len(set(errors))} problemas: no se generan los planos.")
    (ROOT / "plano-cara-superior.svg").write_text(draw_top(parts, links, info))
    (ROOT / "plano-cara-inferior.svg").write_text(draw_bottom(parts, links, info))
    doc = ["# Cableado de la manilla en placa perforada", "",
           "Generado por `tools/plano.py` (no editar a mano). Agujeros: fila A-S (A en el lado lejano) y "
           "columna 1-43 (1 en el codo), vistos desde la cara superior.", "",
           "## Dónde va cada componente", "", parts_table(parts), "",
           "Las tiras de la DevKitC ocupan la fila A (J1) y la fila J (J3), de la columna 3 (pin 22, lado USB) "
           "a la 24 (pin 1, lado antena).", "",
           f"## Puentes ({nb}, alambre desnudo por la cara inferior)", "", bridge_table(links), "",
           f"## Cables ({nc}, aislados)", "", wire_table(links), ""]
    (ROOT / "cableado.md").write_text("\n".join(doc))
    print(f"OK: {len(parts)} piezas, {nb} puentes y {nc} cables; conexiones idénticas a la v2.")


if __name__ == "__main__":
    main()
