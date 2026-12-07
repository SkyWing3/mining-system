"""Ubica las huellas de la manilla v2, dibuja el contorno con las orejas de la correa y define las reglas.

Igual que build_schematic.py, usa las funciones del servidor MCP de KiCad:

    ~/.local/share/uv/tools/mcp-server-kicad/bin/python -I tools/build_pcb.py

Coordenadas en mm con el origen en la esquina superior izquierda del cuerpo de la
placa (se desplaza a OX, OY en la hoja de KiCad), vista desde arriba:

* X va del codo (0) a la mano (L). Y va del lado lejano (0) al lado cercano al
  cuerpo (W), con la manilla en el antebrazo izquierdo.
* La DevKitC va arriba, con sus USB en el borde del codo y la antena hacia la
  pantalla. La pantalla y los botones quedan en el extremo de la mano.
* La batería va debajo, pegada con espuma; el cargador TP4056 también va
  debajo, con su micro-USB en el borde del codo.

Las posiciones de los pads de los módulos TP4056 y MT3608 están en TP4056_PADS y
MT3608_PADS. Salen de los planos acotados de Components101 y coinciden con más de
veinte huellas publicadas de los mismos módulos. Si tu módulo es distinto, mide con
calibre, cambia la tabla y vuelve a generar la placa.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from mcp_server_kicad import pcb
from mcp_server_kicad.models import PointSpec

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import (L, W, OX, OY, LUG, ELBOW_LUG, HAND_LUG, ANTENNA_KEEPOUT, outline,  # noqa: E402
                      slots, board)

ROOT = Path(__file__).resolve().parents[1]
PCB = str(ROOT / "manilla-v2.kicad_pcb")
SCH = str(ROOT / "manilla-v2.kicad_sch")
PRO = str(ROOT / "manilla-v2.kicad_pro")

# --- DevKitC-1 (USB at X = 0, antenna toward +X) -----------------------------------
# Pin n of each row sits at X = PIN1_X - (n - 1) * 2.54. J1 is the far row; J3 has two rows:
# even pads 22.86 mm from J1 (official DevKitC-1 v1.1) and odd pads 25.4 mm (wide clones).
PIN1_X, J1_Y = 61.3, 2.3
J3_ODD_Y = J1_Y + 25.4

# --- OLED 0.96" (27.3 x 27.3 mm, header 1.7 mm from its top edge) --------------------
OLED_X0 = 68.5                      # left edge of the module (5.6 mm past the antenna end)
OLED_CX = OLED_X0 + 27.3 / 2
ACTIVE_CY = 24.0                    # centre of the lit area = centre of the board
OLED_Y0 = ACTIVE_CY - 11.2          # top edge of the module
OLED_PIN_Y = OLED_Y0 + 1.7
OLED_HOLE_Y = OLED_Y0 + 27.3 / 2 + 11.5

# --- 12 x 12 mm buttons: SUBIR / OK / BAJAR, OK aligned with the centre of the screen ---
BTN_X = 103.5
BTN_PITCH = 14.7
BTN_Y = [ACTIVE_CY - BTN_PITCH, ACTIVE_CY, ACTIVE_CY + BTN_PITCH]

# --- power modules, raised on straight pins over large pads (module-local mm, component side up) ---
# Hole centres of each module, x along its length and y from its top edge.
# TP4056 micro-USB with protection (board "03962A"), 26.24 x 17.15 mm. Seen from its component side
# with the USB on the left: IN+ / IN- at the USB end; OUT+ / B+ / B- / OUT- down the far end, B 3.17 mm
# in from OUT. The far column sits between the drawing (24.84) and the published footprints (~24.5).
TP4056_ORIGIN = (1.0, 29.8)         # board position of the module's corner at the USB end
TP4056_SIZE = (26.24, 17.15)
TP4056_PADS = {"TP1": (1.4, 1.4), "TP2": (1.4, 15.75),           # IN+ / IN- (support only)
               "TP3": (24.7, 1.4), "TP4": (24.7, 4.57),          # OUT+ / B+
               "TP5": (24.7, 12.58), "TP6": (24.7, 15.75)}       # B- / OUT-
# MT3608 boost (the 2 A one with the "220" inductor), 37.2 x 17.3 mm. Component side up with VIN on the
# left (elbow): VIN- and VOUT- on the far edge, VIN+ and VOUT+ on the near edge, pads 31.4 x 7.8 mm apart.
MT3608_ORIGIN = (1.0, 30.5)
MT3608_SIZE = (37.2, 17.3)
MT3608_PADS = {"TP7": (2.9, 12.1), "TP8": (2.9, 4.3),            # VIN+ / VIN-
               "TP9": (34.3, 12.5), "TP10": (34.3, 4.7)}         # VOUT+ / VOUT-


def tp4056(ref: str) -> tuple[float, float]:
    """The module sits under the board with its components facing down, so it is seen mirrored."""
    lx, ly = TP4056_PADS[ref]
    return TP4056_ORIGIN[0] + lx, TP4056_ORIGIN[1] + TP4056_SIZE[1] - ly


def mt3608(ref: str) -> tuple[float, float]:
    lx, ly = MT3608_PADS[ref]
    return MT3608_ORIGIN[0] + lx, MT3608_ORIGIN[1] + ly


# reference: (x, y, rotation, layer)
FIXED = {
    # Zocalos de la DevKitC (rotation -90: the pin numbers grow toward the elbow)
    "J1": (PIN1_X, J1_Y, -90, "F.Cu"),
    "J3": (PIN1_X, J3_ODD_Y, -90, "F.Cu"),
    # Pantalla, sensor de temperatura, LED y botones (extremo de la mano)
    "J2": (OLED_CX - 3.81, OLED_PIN_Y, 90, "F.Cu"),     # GND VCC SCL SDA, left to right
    "H1": (OLED_CX - 11.15, OLED_HOLE_Y, 0, "F.Cu"),
    "H2": (OLED_CX + 11.15, OLED_HOLE_Y, 0, "F.Cu"),
    "J4": (70.5, 6.4 - 3.81, 0, "F.Cu"),                  # VIN GND SCL SDA, top to bottom
    "D1": (91.0 - 2.413, 6.0 - 0.762, 0, "F.Cu"),          # staggered pins, body centred at (91, 6)
    "SW1": (BTN_X - 6.25, BTN_Y[0] - 2.5, 0, "F.Cu"),
    "SW2": (BTN_X - 6.25, BTN_Y[1] - 2.5, 0, "F.Cu"),
    "SW3": (BTN_X - 6.25, BTN_Y[2] - 2.5, 0, "F.Cu"),
    # Buzzer y su transistor, bajo la pantalla
    "BZ1": (OLED_CX - 3.8, 29.5, 0, "F.Cu"),
    "R3": (72.5, 19.5, 0, "F.Cu"),
    "R2": (72.5, 22.0, 0, "F.Cu"),
    "Q3": (72.5, 26.0, 0, "F.Cu"),
    "D3": (72.5, 31.0, 0, "F.Cu"),
    # Sensores en la franja cercana: CO (A VCC GND) y microfono (chip hacia arriba)
    "J5": (43.0, 45.0, 90, "F.Cu"),
    "J6": (58.0, 35.69, 90, "F.Cu"),                      # L/R WS SCK
    "J7": (58.0, 43.31, 90, "F.Cu"),                      # GND VDD SD
    # Encendido en el borde del codo, palanca hacia afuera
    "SW4": (2.6, 10.0, -90, "F.Cu"),
    # --- bajo la DevKitC, cara superior (todo < 8 mm de alto) ---
    "C1": (12.5, 8.5, 0, "F.Cu"),
    "D2": (12.5, 15.5, 0, "F.Cu"),
    "Q2": (9.5, 20.5, 0, "F.Cu"),
    "R1": (14.0, 20.5, 0, "F.Cu"),
    "Q4": (21.0, 8.0, 0, "F.Cu"),
    "R4": (21.0, 12.5, 0, "F.Cu"),
    "R5": (21.0, 15.0, 0, "F.Cu"),
    "D4": (27.0, 8.0, 0, "F.Cu"),
    "C4": (27.0, 11.0, 0, "F.Cu"),
    "R8": (38.44, 7.0, 90, "F.Cu"),
    "R7": (40.98, 7.0, 90, "F.Cu"),
    "R6": (43.52, 7.0, 90, "F.Cu"),
    "C2": (49.5, 10.5, 90, "F.Cu"),
    "C3": (49.5, 17.0, 0, "F.Cu"),
    "C5": (54.0, 19.0, 90, "F.Cu"),
    "R9": (44.0, 21.0, 0, "F.Cu"),
    "R10": (47.5, 21.0, 0, "F.Cu"),
    "C6": (51.0, 21.0, 0, "F.Cu"),
    # Proteccion contra inversion, junto al conector de bateria (bajo el modulo de CO)
    "Q1": (43.5, 32.0, 0, "F.Cu"),
    # --- cara inferior ---
    "J8": (38.5, 37.0, 0, "B.Cu"),                        # pins toward the battery
    "M1": (36.0, 8.0, -90, "B.Cu"),
}
FIXED.update({ref: (*tp4056(ref), 0, "B.Cu") for ref in TP4056_PADS})
FIXED.update({ref: (*mt3608(ref), 0, "F.Cu") for ref in MT3608_PADS})

# The autorouter ignores the board-edge clearance: a strip around every edge keeps tracks 0.6 mm away.
EDGE = 0.6

POWER_NETS = ["/GND", "/+3V3", "/+5V", "/BOOST", "/SYS", "/VBAT", "/BAT_IN", "/BAT_N", "/MOT_N", "/BZ_P"]


def check(result) -> None:
    text = str(result)
    print(text[:240])
    if "error" in text.lower() and "0 error" not in text.lower():
        sys.exit(f"Detenido: {text}")


def strip(p: tuple[float, float], q: tuple[float, float]) -> list[PointSpec]:
    """Rectangle of half-width EDGE around the segment p-q, extended EDGE past both ends."""
    (x1, y1), (x2, y2) = p, q
    length = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    nx, ny = -uy * EDGE, ux * EDGE
    a = (x1 - ux * EDGE, y1 - uy * EDGE)
    b = (x2 + ux * EDGE, y2 + uy * EDGE)
    corners = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
    return [PointSpec(x=board(x, y)[0], y=board(x, y)[1]) for x, y in corners]


def segments(points: list[tuple[float, float]]):
    return list(zip(points, points[1:] + points[:1]))


def main() -> None:
    # The board is rebuilt from the schematic every time, so this script can be rerun.
    Path(PCB).unlink(missing_ok=True)
    check(pcb.update_pcb_from_schematic(schematic_path=SCH, pcb_path=PCB, project_path=PRO))
    edges = segments(outline()) + [s for slot in slots() for s in segments(slot)]
    for (x1, y1), (x2, y2) in edges:
        check(pcb.add_pcb_line(*board(x1, y1), *board(x2, y2), layer="Edge.Cuts", width=0.1, pcb_path=PCB))
    for ref, (x, y, rotation, layer) in FIXED.items():
        check(pcb.move_footprint(ref, *board(x, y), rotation=rotation, layer=layer, pcb_path=PCB))
    check(pcb.add_keepout_zone([PointSpec(x=board(x, y)[0], y=board(x, y)[1]) for x, y in ANTENNA_KEEPOUT],
                               layers=["F.Cu", "B.Cu"], no_tracks=True, no_vias=True, no_pads=True,
                               no_copper_pour=True, no_footprints=True, pcb_path=PCB))
    for p, q in edges:
        check(pcb.add_keepout_zone(strip(p, q), layers=["F.Cu", "B.Cu"], no_tracks=True, no_vias=True,
                                   no_pads=False, no_copper_pour=False, no_footprints=False, pcb_path=PCB))
    nets = {item.name for item in pcb.list_pcb_nets(pcb_path=PCB)}
    # KiCad's Default class is offered to the router too: same 0.8/0.4 mm vias as the rest.
    check(pcb.set_net_class("Default", [], track_width=0.25, clearance=0.25, via_size=0.8, via_drill=0.4, pcb_path=PCB))
    check(pcb.set_net_class("Potencia", [n for n in POWER_NETS if n in nets], track_width=0.6, clearance=0.25,
                            via_size=0.8, via_drill=0.4, pcb_path=PCB))
    check(pcb.set_net_class("Senal", sorted(n for n in nets if n not in POWER_NETS and n), track_width=0.25,
                            clearance=0.25, via_size=0.8, via_drill=0.4, pcb_path=PCB))
    print("Placa lista:", PCB, f"({L} x {W} mm, orejas de {LUG} mm en X {ELBOW_LUG} y {HAND_LUG})")


if __name__ == "__main__":
    main()
