"""Contorno de la manilla v2: cuerpo, orejas para la correa y ranuras. Lo usan build_pcb y finish_pcb."""
from __future__ import annotations

OX, OY = 100.0, 100.0               # where the board's top-left corner sits on the KiCad sheet
L, W = 113.0, 48.0                  # body: elbow to hand, far side to near side
CHAMFER = 1.5
LUG = 8.5                           # how far each strap lug sticks out past the long edges
ELBOW_LUG = (5.0, 35.0)             # X range of the lugs for the strap on the elbow side
HAND_LUG = (79.0, 109.0)            # X range of the lugs for the strap on the hand side
SLOT_MARGIN = 2.0                   # slot ends inset from the lug ends: 26 mm slots for 20-25 mm straps
SLOT = (2.5, 5.5)                   # slot depth range measured from the body edge: 3 mm wide

# Under the DevKitC antenna and past its end: no copper, no parts (both layers). The notch keeps
# the J1 pins (Y 2.3) and the J3 rows (Y 25.16 / 27.7) outside.
ANTENNA_KEEPOUT = [(55.0, 4.3), (63.5, 4.3), (63.5, 0.0), (68.0, 0.0), (68.0, 30.0), (63.5, 30.0), (63.5, 23.3),
                   (55.0, 23.3)]


def board(x: float, y: float) -> tuple[float, float]:
    return round(OX + x, 3), round(OY + y, 3)


def _lug(x0: float, x1: float, edge: float, out: float) -> list[tuple[float, float]]:
    """Corner points of one lug, walking clockwise. out is +1 below the near edge, -1 above the far edge."""
    tip = edge + out * LUG
    back = tip - out * CHAMFER
    if out < 0:   # far side, walking toward +X
        return [(x0, edge), (x0, back), (x0 + CHAMFER, tip), (x1 - CHAMFER, tip), (x1, back), (x1, edge)]
    return [(x1, edge), (x1, back), (x1 - CHAMFER, tip), (x0 + CHAMFER, tip), (x0, back), (x0, edge)]


def outline() -> list[tuple[float, float]]:
    """Closed outline (last point joins the first), clockwise on screen."""
    c = CHAMFER
    pts = [(0.0, c), (c, 0.0)]
    pts += _lug(*ELBOW_LUG, 0.0, -1) + _lug(*HAND_LUG, 0.0, -1)
    pts += [(L - c, 0.0), (L, c), (L, W - c), (L - c, W)]
    pts += _lug(*HAND_LUG, W, +1) + _lug(*ELBOW_LUG, W, +1)
    pts += [(c, W), (0.0, W - c)]
    return pts


def slots() -> list[list[tuple[float, float]]]:
    out = []
    for x0, x1 in (ELBOW_LUG, HAND_LUG):
        a, b = x0 + SLOT_MARGIN, x1 - SLOT_MARGIN
        for y0, y1 in ((-SLOT[1], -SLOT[0]), (W + SLOT[0], W + SLOT[1])):
            out.append([(a, y0), (b, y0), (b, y1), (a, y1)])
    return out
