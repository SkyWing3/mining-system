"""Genera el esquemático de la manilla minera v2 (placa portadora enchufable).

Todos los módulos que ya existen (ESP32-S3 DevKitC, OLED, MLX90614, SEN0564,
INMP441) se enchufan en zócalos hembra; el cargador TP4056 y el elevador MT3608
se montan sobre pads grandes; las alertas (LED RGB, buzzer, motor) y sus
transistores van soldados en la placa.

Usa las funciones del servidor MCP de KiCad (mcp-server-kicad), así que el
.kicad_sch nunca se edita a mano:

    ~/.local/share/uv/tools/mcp-server-kicad/bin/python -I tools/build_schematic.py

Cada ejecución borra el esquemático y lo vuelve a crear desde estas tablas.
Los pines siguen a esp32-device/config/settings.example.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

from mcp_server_kicad import project, schematic
from mcp_server_kicad.models import PinRefSpec

ROOT = Path(__file__).resolve().parents[1]
NAME = "manilla-v2"
SCH = str(ROOT / f"{NAME}.kicad_sch")
PRO = str(ROOT / f"{NAME}.kicad_pro")

# --- footprints -----------------------------------------------------------------
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
CP63 = "Capacitor_SMD:CP_Elec_6.3x5.4"
SMA = "Diode_SMD:D_SMA"
SOD123 = "Diode_SMD:D_SOD-123"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOCKET = "Connector_PinSocket_2.54mm:PinSocket_1x{:02d}_P2.54mm_Vertical"
SOCKET_2X22 = "Connector_PinSocket_2.54mm:PinSocket_2x22_P2.54mm_Vertical"
BAT_HEADER = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Horizontal"
MOTOR_WIRES = "Connector_Wire:SolderWire-0.1sqmm_1x02_P3.6mm_D0.4mm_OD1mm"
BUZZER = "Buzzer_Beeper:Buzzer_12x9.5RM7.6"
RGB = "LED_THT:LED_D5.0mm-4_RGB_Staggered_Pins"
BUTTON = "Button_Switch_THT:SW_PUSH-12mm"
SLIDE = "Button_Switch_THT:SW_Slide_SPDT_Angled_CK_OS102011MA1Q"
# Module pads: the pin of each module lands on one. On the TP4056 the B and OUT holes are only 3.2 mm
# apart, so those four get 2 mm pads; its IN pads (support only) 2.5 mm; the MT3608 4 mm.
PAD_TP = "TestPoint:TestPoint_Pad_2.0x2.0mm"
PAD_TP_IN = "TestPoint:TestPoint_Pad_2.5x2.5mm"
PAD_MT = "TestPoint:TestPoint_Pad_4.0x4.0mm"
HOLE = "MountingHole:MountingHole_2.2mm_M2"

# --- components: reference, lib_id, value, x, y, rotation, footprint ----------------
# Rows of the A3 sheet (mm). Each part sits in its own cell so label stubs never touch.
ROW = [38.1, 78.74, 119.38, 160.02, 200.66, 241.3]
X = [30.48 + 25.4 * i for i in range(11)]
TP = "Connector:TestPoint"

PARTS = [
    # Bateria: conector macho en angulo (el enchufe rojo de la LiPo calza en el), proteccion contra
    # inversion (Q1) y modulo cargador TP4056 micro-USB con proteccion (03962A), soldado sobre pads.
    ("J8", "Connector_Generic:Conn_01x02", "Bateria LiPo", X[0], ROW[0], 0, BAT_HEADER),
    ("Q1", "Transistor_FET:Q_PMOS_GSD", "AO3401A", X[1], ROW[0], 0, SOT23),
    ("TP3", TP, "TP4056 OUT+", X[2], ROW[0], 0, PAD_TP),
    ("TP4", TP, "TP4056 B+", X[3], ROW[0], 0, PAD_TP),
    ("TP5", TP, "TP4056 B-", X[4], ROW[0], 0, PAD_TP),
    ("TP6", TP, "TP4056 OUT-", X[5], ROW[0], 0, PAD_TP),
    ("TP1", TP, "TP4056 IN+ (apoyo)", X[6], ROW[0], 0, PAD_TP_IN),
    ("TP2", TP, "TP4056 IN- (apoyo)", X[7], ROW[0], 0, PAD_TP_IN),
    # Encendido: el interruptor solo mueve la compuerta de Q2, que lleva toda la corriente.
    ("SW4", "Switch:SW_SPDT", "Encendido", X[8], ROW[0], 0, SLIDE),
    ("Q2", "Transistor_FET:Q_PMOS_GSD", "AO3401A", X[9], ROW[0], 0, SOT23),
    ("R1", "Device:R", "100k", X[10], ROW[0], 0, R0805),
    # Elevador MT3608 (modulo sobre pads) -> D2 -> pin 5V de la DevKitC
    ("TP7", TP, "MT3608 VIN+", X[0], ROW[1], 0, PAD_MT),
    ("TP8", TP, "MT3608 VIN-", X[1], ROW[1], 0, PAD_MT),
    ("TP9", TP, "MT3608 VOUT+", X[2], ROW[1], 0, PAD_MT),
    ("TP10", TP, "MT3608 VOUT-", X[3], ROW[1], 0, PAD_MT),
    ("D2", "Device:D_Schottky", "SS14", X[4], ROW[1], 0, SMA),
    ("C1", "Device:C_Polarized", "220uF 10V", X[5], ROW[1], 0, CP63),
    ("C2", "Device:C_Polarized", "220uF 6.3V", X[6], ROW[1], 0, CP63),
    ("C3", "Device:C", "100nF", X[7], ROW[1], 0, C0805),
    # Medicion de bateria (GPIO1, reservada: el firmware actual no la lee)
    ("R9", "Device:R", "100k", X[8], ROW[1], 0, R0805),
    ("R10", "Device:R", "100k", X[9], ROW[1], 0, R0805),
    ("C6", "Device:C", "100nF", X[10], ROW[1], 0, C0805),
    # Modulos enchufables
    ("J2", "Connector_Generic:Conn_01x04", "OLED", X[0], ROW[2], 0, SOCKET.format(4)),
    ("J4", "Connector_Generic:Conn_01x04", "MLX90614 GY-906", X[1] + 7.62, ROW[2], 0, SOCKET.format(4)),
    ("J5", "Connector_Generic:Conn_01x03", "SEN0564 CO", X[3], ROW[2], 0, SOCKET.format(3)),
    ("C5", "Device:C", "100nF", X[4], ROW[2], 0, C0805),
    ("J6", "Connector_Generic:Conn_01x03", "INMP441 L/R WS SCK", X[5], ROW[2], 0, SOCKET.format(3)),
    ("J7", "Connector_Generic:Conn_01x03", "INMP441 GND VDD SD", X[6] + 7.62, ROW[2], 0, SOCKET.format(3)),
    ("H1", "Mechanical:MountingHole", "Apoyo OLED", X[8], ROW[2], 0, HOLE),
    ("H2", "Mechanical:MountingHole", "Apoyo OLED", X[9], ROW[2], 0, HOLE),
    # Interfaz: LED RGB, pulsadores de 12 mm
    ("R6", "Device:R", "120", X[0], ROW[3], 0, R0805),
    ("R7", "Device:R", "47", X[1], ROW[3], 0, R0805),
    ("R8", "Device:R", "47", X[2], ROW[3], 0, R0805),
    ("D1", "Device:LED_RKGB", "RGB catodo comun", X[3] + 2.54, ROW[3], 0, RGB),
    ("SW1", "Switch:SW_Push", "SUBIR", X[5], ROW[3], 0, BUTTON),
    ("SW2", "Switch:SW_Push", "OK", X[6] + 5.08, ROW[3], 0, BUTTON),
    ("SW3", "Switch:SW_Push", "BAJAR", X[8], ROW[3], 0, BUTTON),
    # Buzzer activo en bajo (PNP de lado alto) y motor vibrador (N-MOSFET de lado bajo)
    ("BZ1", "Device:Buzzer", "Buzzer activo 3V", X[0], ROW[4], 0, BUZZER),
    ("D3", "Device:D", "1N4148W", X[1], ROW[4], 0, SOD123),
    ("Q3", "Transistor_BJT:Q_PNP_BEC", "MMBT3906", X[2], ROW[4], 0, SOT23),
    ("R2", "Device:R", "1k", X[3], ROW[4], 0, R0805),
    ("R3", "Device:R", "10k", X[4], ROW[4], 0, R0805),
    ("Q4", "Transistor_FET:Q_NMOS_GSD", "AO3400A", X[5], ROW[4], 0, SOT23),
    ("R4", "Device:R", "100", X[6], ROW[4], 0, R0805),
    ("R5", "Device:R", "100k", X[7], ROW[4], 0, R0805),
    ("M1", "Motor:Motor_DC", "Motor moneda 3V", X[8], ROW[4], 0, MOTOR_WIRES),
    ("D4", "Device:D", "1N4148W", X[9], ROW[4], 0, SOD123),
    ("C4", "Device:C", "100nF", X[10], ROW[4], 0, C0805),
    # DevKitC: J1 (pin 1 en el extremo de la antena). J3 es doble: los pines pares son la fila de la
    # DevKitC-1 oficial (22.86 mm de J1) y los impares la de clones anchos tipo YD (25.4 mm).
    ("J1", "Connector:Conn_01x22_Socket", "DevKitC J1", 330.2, 119.38, 0, SOCKET.format(22)),
    ("J3", "Connector_Generic:Conn_02x22_Odd_Even", "DevKitC J3 (par oficial / impar YD)", 373.38, 119.38, 0,
     SOCKET_2X22),
]


def j3(pin: int) -> list[tuple[str, str]]:
    """Both J3 rows: pad 2n is the official DevKitC-1 row, pad 2n-1 the wide-clone row."""
    return [("J3", str(2 * pin)), ("J3", str(2 * pin - 1))]


# --- nets: name -> [(reference, pin), ...] ---------------------------------------
NETS = {
    "GND": [("J1", "22")] + j3(1) + j3(21) + j3(22) + [
        ("TP6", "1"), ("TP8", "1"), ("TP10", "1"), ("SW4", "1"), ("C1", "2"), ("C2", "2"), ("C3", "2"),
        ("C5", "2"), ("C6", "2"), ("R10", "2"), ("J2", "1"), ("J4", "2"), ("J5", "3"), ("J6", "1"), ("J7", "1"),
        ("D1", "2"), ("SW1", "2"), ("SW2", "2"), ("SW3", "2"), ("BZ1", "2"), ("D3", "2"), ("Q4", "2"),
        ("R5", "2")],
    "+3V3": [("J1", "1"), ("J1", "2"), ("C2", "1"), ("C3", "1"), ("J2", "2"), ("J4", "1"), ("J5", "2"),
             ("J7", "2"), ("Q3", "2"), ("R3", "1"), ("M1", "1"), ("D4", "1"), ("C4", "1")],
    "+5V": [("J1", "21"), ("D2", "1"), ("C1", "1")],
    "BOOST": [("TP9", "1"), ("D2", "2")],
    "SYS": [("Q2", "3"), ("TP7", "1"), ("R9", "1")],
    "VBAT": [("Q1", "2"), ("TP3", "1"), ("TP4", "1"), ("Q2", "2"), ("R1", "1")],
    "BAT_IN": [("J8", "1"), ("Q1", "3")],
    "BAT_N": [("J8", "2"), ("TP5", "1"), ("Q1", "1")],
    "PWR_EN": [("Q2", "1"), ("R1", "2"), ("SW4", "2")],
    "VBAT_SENSE": [("R9", "2"), ("R10", "1"), ("C6", "1")] + j3(4),
    "I2C_SDA": [("J1", "12"), ("J2", "4"), ("J4", "4")],
    "I2C_SCL": [("J1", "15"), ("J2", "3"), ("J4", "3")],
    "CO_OUT": [("J1", "4"), ("J5", "1"), ("C5", "1")],
    "MIC_WS": [("J6", "2")] + j3(6),
    "MIC_SCK": [("J6", "3")] + j3(7),
    "MIC_SD": [("J7", "3")] + j3(8),
    "BTN_UP": [("J1", "5"), ("SW1", "1")],
    "BTN_DOWN": [("J1", "6"), ("SW3", "1")],
    "BTN_OK": [("J1", "7"), ("SW2", "1")],
    "LED_R": [("J1", "8"), ("R6", "1")],
    "LED_G": [("J1", "9"), ("R7", "1")],
    "LED_B": [("J1", "10"), ("R8", "1")],
    "LED_RA": [("R6", "2"), ("D1", "1")],
    "LED_GA": [("R7", "2"), ("D1", "3")],
    "LED_BA": [("R8", "2"), ("D1", "4")],
    "BUZZER": [("J1", "11"), ("R2", "1")],
    "BZ_B": [("R2", "2"), ("R3", "2"), ("Q3", "1")],
    "BZ_P": [("Q3", "3"), ("BZ1", "1"), ("D3", "1")],
    "MOTOR": [("J1", "16"), ("R4", "1")],
    "MOT_G": [("R4", "2"), ("R5", "1"), ("Q4", "1")],
    "MOT_N": [("Q4", "3"), ("M1", "2"), ("D4", "2"), ("C4", "2")],
}

# DevKitC pins the wristband does not use, the TP4056 input pads (support only) and the
# unused throw of the slide switch.
NO_CONNECT = ([("J1", p) for p in ("3", "13", "14", "17", "18", "19", "20")]
              + [ref_pin for pin in (2, 3, 5, *range(9, 21)) for ref_pin in j3(pin)]
              + [("TP1", "1"), ("TP2", "1"), ("SW4", "3")])

# Nets whose power inputs have no power output driving them (filled in if ERC asks for it).
POWER_FLAGS: list[str] = []

TEXTS = [
    ("Bateria: enchufe de la LiPo en J8, Q1 corta si se enchufa al reves; TP4056 micro-USB (carga y proteccion)",
     22.86, 22.86),
    ("Encendido: SW4 lleva PWR_EN a GND y Q2 conecta VBAT -> SYS. MT3608 a 5.2 V -> D2 -> pin 5V", 22.86, 63.5),
    ("Modulos enchufables: OLED y MLX90614 por I2C (GPIO 8/9), SEN0564 en GPIO4, INMP441 por I2S (42/41/40)",
     22.86, 104.14),
    ("Interfaz: LED RGB catodo comun (GPIO 15/16/17), pulsadores SUBIR 5, BAJAR 6, OK 7 a GND", 22.86, 144.78),
    ("Buzzer en GPIO18 activo en bajo (PNP), motor en GPIO10 activo en alto (AO3400A)", 22.86, 185.42),
    ("DevKitC-1: J1 y J3; J3 doble (pares a 22.86 mm = oficial, impares a 25.4 mm = clon YD)", 304.8, 66.04),
]


def check(result: str) -> None:
    text = str(result)
    print(text[:300])
    if "error" in text.lower() or "refus" in text.lower():
        sys.exit(f"Detenido: {text}")


def main() -> None:
    sch = Path(SCH)
    if sch.exists():
        sch.unlink()
    if Path(PRO).exists():
        check(project.create_schematic(SCH))
    else:
        check(project.create_project(str(ROOT), NAME))
    check(schematic.set_page_size("A3", schematic_path=SCH))
    for ref, lib_id, value, x, y, rot, footprint in PARTS:
        check(schematic.place_component(lib_id, ref, value, x, y, rot, schematic_path=SCH, project_path=PRO))
        check(schematic.set_component_property(ref, "Footprint", footprint, schematic_path=SCH))
    for index, net in enumerate(POWER_FLAGS):
        ref = f"#FLG{index + 1:02d}"
        check(schematic.add_power_symbol("power:PWR_FLAG", ref, 30.48 + 15.24 * index, 276.86,
                                         schematic_path=SCH, project_path=PRO))
        NETS[net].append((ref, "1"))
    for net, pins in NETS.items():
        check(schematic.wire_pins_to_net([PinRefSpec(reference=r, pin=p) for r, p in pins], net, schematic_path=SCH))
    for ref, pin in NO_CONNECT:
        check(schematic.no_connect_pin(ref, pin, schematic_path=SCH))
    for text, x, y in TEXTS:
        # KiCad centers text on its anchor: shift it so the text starts at x.
        check(schematic.add_text(text, round(x + 0.635 * len(text), 2), y, schematic_path=SCH))
    print("Esquemático generado:", SCH)


if __name__ == "__main__":
    main()
