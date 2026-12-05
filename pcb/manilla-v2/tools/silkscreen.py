"""Serigrafía de la manilla v2: dónde va cada módulo, qué pin es cada uno y cómo se arma.

Las posiciones salen de las mismas tablas que build_pcb.py, así que si cambia un
módulo cambia su dibujo.
"""
from __future__ import annotations

import math

from mcp_server_kicad import pcb

from build_pcb import (BTN_X, BTN_Y, J1_Y, MT3608_ORIGIN, MT3608_SIZE, OLED_CX, OLED_PIN_Y, OLED_X0, OLED_Y0,
                       TP4056_ORIGIN, TP4056_SIZE, mt3608, tp4056)  # noqa: F401
import stroke_text
from geometry import L, W, board

LINE = 0.15


def _line(path, x1, y1, x2, y2, layer):
    pcb.add_pcb_line(*board(x1, y1), *board(x2, y2), layer=layer, width=LINE, pcb_path=path)


def _circle(path, cx, cy, r, layer, sides=28):
    pts = [(cx + r * math.cos(2 * math.pi * i / sides), cy + r * math.sin(2 * math.pi * i / sides))
           for i in range(sides + 1)]
    for a, b in zip(pts, pts[1:]):
        _line(path, *a, *b, layer)


def _corners(path, x0, y0, x1, y1, layer, tick=2.0, which="1234"):
    """Corner ticks of a module that hovers above the board (the rest of its outline would hit pads)."""
    for corner, (x, y, dx, dy) in zip("1234", ((x0, y0, 1, 1), (x1, y0, -1, 1), (x1, y1, -1, -1), (x0, y1, 1, -1))):
        if corner not in which:
            continue
        _line(path, x, y, x + dx * tick, y, layer)
        _line(path, x, y, x, y + dy * tick, layer)




def add(path: str) -> None:
    top, bottom = "F.SilkS", "B.SilkS"
    # --- title and DevKitC ---
    def label(text, x, y, height=1.0, rotation=0):
        stroke_text.add(text, x, y, height, path, layer=top, rotation=rotation)

    label("MANILLA MINERA V2", 37.0, 14.0)
    label("DEVKITC - USB AL CODO", 37.0, 16.4, 0.9)
    label("J3 INTERIOR OFICIAL - EXTERIOR CLON", 32.0, 22.8, 0.9)
    _corners(path, 2.0, J1_Y - 1.3, 62.87, J1_Y - 1.3 + 25.46, top, which="124")
    # --- slide switch (lever out of the elbow edge; the slider joins the middle pin with the pin 1 side) ---
    label("ON", 6.4, 8.6, 0.9)
    label("OFF", 6.6, 15.6, 0.9)
    # --- OLED, temperature sensor, LED, buttons ---
    oled_x1 = OLED_X0 + 27.3
    _corners(path, OLED_X0, OLED_Y0, oled_x1 - 1.6, OLED_Y0 + 27.3, top, which="12")
    for i, name in enumerate(("GND", "VCC", "SCL", "SDA")):
        label(name, OLED_CX - 3.81 + 2.54 * i, OLED_PIN_Y + 2.9, 0.9, rotation=90)
    label("OLED", OLED_CX, OLED_PIN_Y - 2.4)
    for i, name in enumerate(("VIN", "GND", "SCL", "SDA")):
        label(name, 66.2, 2.59 + 2.54 * i, 0.9)
    label("MLX90614", 78.0, 6.4)
    for name, y in zip(("SUBIR", "OK", "BAJAR"), BTN_Y):
        label(name, L - 1.0, y, 0.9, rotation=90)
    # --- CO sensor and microphone (chip and labels facing up) ---
    for i, name in enumerate(("A", "VCC", "GND")):
        label(name, 43.0 + 2.54 * i, 42.9, 0.8)
    label("CO", 40.0, 42.9)
    _circle(path, 60.54, 39.5, 7.2, top)
    for i, name in enumerate(("L/R", "WS", "SCK")):
        label(name, 58.0 + 2.54 * i, 33.6, 0.8)
    for i, name in enumerate(("GND", "VDD", "SD")):
        label(name, 58.0 + 2.54 * i, 45.6, 0.8)
    label("MIC", 60.54, 39.5)
    # --- MT3608 boost module, raised on its pins over the four pads ---
    mx0, my0 = MT3608_ORIGIN
    # Long edges only: the short one on the hand side would cross the battery plug.
    _line(path, mx0, my0 - 0.5, mx0 + MT3608_SIZE[0], my0 - 0.5, top)
    _line(path, mx0, W - 1.0, mx0 + MT3608_SIZE[0], W - 1.0, top)
    for ref, name in (("TP7", "IN+"), ("TP8", "IN-"), ("TP9", "OUT+"), ("TP10", "OUT-")):
        x, y = mt3608(ref)
        label(name, x + (4.0 if x < 19 else -5.6), y)   # OUT labels clear the BOOST via left of OUT+
    label("MT3608 AJUSTAR A 5.2 V", 19.6, 38.2, 0.9)
    label("ANTES DE ENCHUFAR LA DEVKITC", 19.6, 39.7, 0.9)
    # --- bottom: TP4056 charger (components facing out), battery, plug and motor ---
    tx0, ty0 = TP4056_ORIGIN
    _line(path, tx0 + 4.5, ty0 - 0.4, tx0 + TP4056_SIZE[0] - 4.5, ty0 - 0.4, bottom)
    _line(path, tx0 + 4.5, W - 1.0, tx0 + TP4056_SIZE[0] - 4.5, W - 1.0, bottom)
    for ref, name in (("TP1", "IN+"), ("TP2", "IN-"), ("TP3", "OUT+"), ("TP4", "B+"), ("TP5", "B-"),
                      ("TP6", "OUT-")):
        x, y = tp4056(ref)
        stroke_text.add(name, x + (3.6 if x < 14 else -4.2), y, 1.2, path)
    stroke_text.add("TP4056 03962A", 14.0, 37.4, 1.2, path)
    stroke_text.add("MICRO USB AL CODO", 14.0, 39.6, 1.2, path)
    stroke_text.add("+ ROJO", 33.6, 37.0, 1.0, path)
    stroke_text.add("- NEGRO", 33.6, 34.46, 1.0, path)
    # Battery 55 x 27 mm: corner marks only, a full outline would cross the THT pads.
    _corners(path, 52.5, 10.5, 107.5, 37.5, bottom, tick=4.0)
    stroke_text.add("BATERIA LIPO 1200 MAH", 78.0, 21.0, 1.5, path)
    stroke_text.add("ESPUMA AISLANTE 2 MM", 78.0, 24.0, 1.5, path)
    _circle(path, 43.0, 9.8, 5.0, bottom)
    stroke_text.add("MOTOR", 43.0, 9.8, 1.2, path)
    stroke_text.add("+", 36.0, 6.2, 1.2, path)
    stroke_text.add("-", 36.0, 13.4, 1.2, path)
    stroke_text.add("MANILLA MINERA V2", 30.0, 21.0, 1.5, path)
