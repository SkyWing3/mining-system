"""Paso final: toma la placa ruteada por Freerouting, la limpia, agrega los planos de tierra y la serigrafía.

    ~/.local/share/uv/tools/mcp-server-kicad/bin/python -I tools/finish_pcb.py [placa_ruteada]

Por defecto lee output/routing/manilla-v2_routed.kicad_pcb y escribe el
resultado en manilla-v2.kicad_pcb (la placa sin rutear queda como
output/manilla-v2-sin-rutear.kicad_pcb).
"""
from __future__ import annotations

import runpy
import shutil
import sys
from pathlib import Path

from mcp_server_kicad import pcb
from mcp_server_kicad.models import PointSpec

sys.path.insert(0, str(Path(__file__).resolve().parent))
import silkscreen  # noqa: E402
from geometry import CHAMFER, L, W, board  # noqa: E402
from widen_necks import widen  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "manilla-v2.kicad_pcb"
ROUTED = ROOT / "output" / "routing" / "manilla-v2_routed.kicad_pcb"
UNROUTED = ROOT / "output" / "manilla-v2-sin-rutear.kicad_pcb"

# GND pour over the body only: the strap lugs stay bare.
c = CHAMFER
BODY = [(0, c), (c, 0), (L - c, 0), (L, c), (L, W - c), (L - c, W), (c, W), (0, W - c)]


def check(result) -> None:
    text = str(result)
    print(text[:240])
    if "error" in text.lower() and "0 error" not in text.lower():
        sys.exit(f"Detenido: {text}")


def main() -> None:
    routed = Path(sys.argv[1]) if len(sys.argv) > 1 else ROUTED
    if not routed.exists():
        sys.exit(f"No existe {routed}: ejecuta primero el autoruteo.")
    if not pcb.list_pcb_traces(pcb_path=str(PCB)):   # a rerun must not overwrite the unrouted copy
        shutil.copyfile(PCB, UNROUTED)
    shutil.copyfile(routed, PCB)
    path = str(PCB)
    check(pcb.remove_dangling_tracks(pcb_path=path))
    widen(path)
    outline = [PointSpec(x=board(x, y)[0], y=board(x, y)[1]) for x, y in BODY]
    for layer in ("F.Cu", "B.Cu"):
        check(pcb.add_copper_zone("/GND", layer, outline, clearance=0.25, min_thickness=0.25, thermal_relief=True,
                                  thermal_gap=0.3, thermal_bridge_width=0.4, priority=0, pcb_path=path))
    silkscreen.add(path)
    check(pcb.fill_zones(pcb_path=path))
    # Stitching vias where the GND pour reaches a pad with too few thermal spokes.
    sys.argv = [str(ROOT / "tools" / "stitch_vias.py"), path]
    runpy.run_path(sys.argv[0], run_name="__main__")
    print("Placa terminada:", path)


if __name__ == "__main__":
    main()
