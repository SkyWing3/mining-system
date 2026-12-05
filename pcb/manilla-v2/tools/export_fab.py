"""Genera el paquete de fabricación en fabricacion/ a partir de la placa terminada.

    ~/.local/share/uv/tools/mcp-server-kicad/bin/python -I tools/export_fab.py

Los PDF de montaje salen a escala 1:1 en A4: se imprimen al 100 % para apoyar
los módulos encima y comprobar pads y pines antes de mandar a fabricar.
"""
import shutil
import subprocess
import zipfile
from pathlib import Path

from mcp_server_kicad import pcb, schematic

ROOT = Path(__file__).resolve().parents[1]
PCB = str(ROOT / "manilla-v2.kicad_pcb")
SCH = str(ROOT / "manilla-v2.kicad_sch")
FAB = ROOT / "fabricacion"
GERBERS = FAB / "gerbers"
DOCS = FAB / "documentos"
TMP = ROOT / "output" / "fab"
JOIN = "/System/Library/Automator/Combine PDF Pages.action/Contents/MacOS/join"


def main() -> None:
    for folder in (GERBERS, DOCS, TMP):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    pcb.export_gerbers(pcb_path=PCB, output_dir=str(GERBERS), include_drill=True,
                       layers=["F.Cu", "B.Cu", "F.Mask", "B.Mask", "F.SilkS", "B.SilkS", "F.Paste", "B.Paste",
                               "Edge.Cuts"])
    with zipfile.ZipFile(FAB / "manilla-v2-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(GERBERS.iterdir()):
            archive.write(file, f"gerbers/{file.name}")
    shutil.move(schematic.export_bom(schematic_path=SCH, output_dir=str(TMP)).path, DOCS / "bom.csv")
    shutil.move(pcb.export_positions(pcb_path=PCB, output_dir=str(TMP)).path, DOCS / "posiciones-smd.pos")
    shutil.move(schematic.export_schematic(format="pdf", schematic_path=SCH, output_dir=str(TMP)).path,
                DOCS / "esquematico.pdf")
    # Mask openings show every pad without the ground pour hiding them.
    for name, layers in (("montaje-cara-superior-1a1", ["F.Fab", "F.SilkS", "F.Mask", "Edge.Cuts"]),
                         ("montaje-cara-inferior-1a1", ["B.Fab", "B.SilkS", "B.Mask", "Edge.Cuts"])):
        out = TMP / name
        out.mkdir()
        shutil.move(pcb.export_pcb(format="pdf", pcb_path=PCB, output_dir=str(out), layers=layers).path,
                    DOCS / f"{name}.pdf")
    # One PDF for fabs whose upload form takes a single file and no zip: both copper layers, then both
    # assembly drawings. Uses the PDF joiner bundled with macOS; elsewhere this step is skipped.
    pages = []
    for name, layers in (("cobre-superior", ["F.Cu", "Edge.Cuts"]), ("cobre-inferior", ["B.Cu", "Edge.Cuts"])):
        out = TMP / name
        out.mkdir()
        pages.append(pcb.export_pcb(format="pdf", pcb_path=PCB, output_dir=str(out), layers=layers).path)
    pages += [str(DOCS / "montaje-cara-superior-1a1.pdf"), str(DOCS / "montaje-cara-inferior-1a1.pdf")]
    if Path(JOIN).exists():
        subprocess.run([JOIN, "--output", str(DOCS / "revision-para-fabricante.pdf"), *pages], check=True)
    else:
        print("Sin la herramienta de macOS para unir PDF: no se genera revision-para-fabricante.pdf")
    shutil.move(pcb.export_3d(format="step", pcb_path=PCB, output_dir=str(TMP)).path, DOCS / "manilla-v2-3d.step")
    for side, name in (("top", "vista-superior"), ("bottom", "vista-inferior")):
        result = pcb.export_3d(format="render", pcb_path=PCB, output_dir=str(TMP), width=2000, height=1100, side=side,
                               quality="high")
        shutil.move(result.path, DOCS / f"{name}.png")
    for file in sorted(DOCS.iterdir()):
        print(f"{file.name:40s} {file.stat().st_size:>9d} bytes")
    print("Gerbers:", len(list(GERBERS.iterdir())), "archivos")


if __name__ == "__main__":
    main()
