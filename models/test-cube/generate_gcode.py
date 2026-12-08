#!/usr/bin/env python3
"""Generate a light hollow calibration cube G-code for Ender 3 Pro.

Defaults: 12 mm cube, 0% infill, 2 walls, 3 bottom + 2 top solid layers.
Uses very little filament while still testing motion, extrusion, and temps.
"""

from __future__ import annotations

import math
from pathlib import Path

HERE = Path(__file__).resolve().parent

NOZZLE = 0.4
FILAMENT_D = 1.75
LAYER = 0.28
# Extra clearance so a slightly low bed/Z-offset does not dig into the mat.
# Raise further (e.g. 0.35) if it still scrapes; lower toward 0.10 after leveling.
Z_OFFSET = 0.25
LINE_W = 0.45
SIZE = 12.0
WALLS = 2
BOTTOM = 3
TOP = 2
NOZZLE_TEMP = 200
BED_TEMP = 60
TRAVEL = 150.0
PRINT = 50.0
FIRST = 25.0
RETRACT = 5.0
RETRACT_SPEED = 40.0
BED_W = 220.0
BED_D = 220.0


def e_per_mm(width: float = LINE_W, height: float = LAYER) -> float:
    return (width * height) / (math.pi * (FILAMENT_D / 2) ** 2)


def fmt(n: float) -> str:
    return f"{n:.4f}".rstrip("0").rstrip(".")


class Writer:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.e = 0.0
        self.x = 0.0
        self.y = 0.0
        self.z = 0.0
        self.retracted = False

    def raw(self, s: str = "") -> None:
        self.lines.append(s)

    def move(
        self,
        x: float | None = None,
        y: float | None = None,
        z: float | None = None,
        f: float | None = None,
    ) -> None:
        parts = ["G0"]
        if x is not None:
            self.x = x
            parts.append(f"X{fmt(x)}")
        if y is not None:
            self.y = y
            parts.append(f"Y{fmt(y)}")
        if z is not None:
            self.z = z
            parts.append(f"Z{fmt(z)}")
        if f is not None:
            parts.append(f"F{fmt(f)}")
        self.raw(" ".join(parts))

    def extrude_to(self, x: float, y: float, f: float) -> None:
        dist = math.hypot(x - self.x, y - self.y)
        self.e += dist * e_per_mm()
        self.x, self.y = x, y
        self.raw(f"G1 X{fmt(x)} Y{fmt(y)} E{fmt(self.e)} F{fmt(f)}")

    def retract(self) -> None:
        if self.retracted:
            return
        self.e -= RETRACT
        self.raw(f"G1 E{fmt(self.e)} F{fmt(RETRACT_SPEED * 60)}")
        self.retracted = True

    def unretract(self) -> None:
        if not self.retracted:
            return
        self.e += RETRACT
        self.raw(f"G1 E{fmt(self.e)} F{fmt(RETRACT_SPEED * 60)}")
        self.retracted = False

    def rect(self, x0: float, y0: float, x1: float, y1: float, f: float) -> None:
        self.move(x=x0, y=y0, f=TRAVEL * 60)
        self.unretract()
        self.extrude_to(x1, y0, f)
        self.extrude_to(x1, y1, f)
        self.extrude_to(x0, y1, f)
        self.extrude_to(x0, y0, f)
        self.retract()

    def solid_fill(self, x0: float, y0: float, x1: float, y1: float, f: float, angle_deg: float) -> None:
        spacing = LINE_W * 0.9
        horizontal = int(angle_deg) % 180 < 90
        if horizontal:
            y = y0 + LINE_W / 2
            flip = False
            while y <= y1 - LINE_W / 2 + 1e-6:
                if not flip:
                    self.move(x=x0 + LINE_W / 2, y=y, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(x1 - LINE_W / 2, y, f)
                else:
                    self.move(x=x1 - LINE_W / 2, y=y, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(x0 + LINE_W / 2, y, f)
                self.retract()
                flip = not flip
                y += spacing
        else:
            x = x0 + LINE_W / 2
            flip = False
            while x <= x1 - LINE_W / 2 + 1e-6:
                if not flip:
                    self.move(x=x, y=y0 + LINE_W / 2, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(x, y1 - LINE_W / 2, f)
                else:
                    self.move(x=x, y=y1 - LINE_W / 2, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(x, y0 + LINE_W / 2, f)
                self.retract()
                flip = not flip
                x += spacing


def build() -> str:
    w = Writer()
    cx, cy = BED_W / 2, BED_D / 2
    half = SIZE / 2
    x0, y0 = cx - half, cy - half
    x1, y1 = cx + half, cy + half
    layers = max(1, int(round(SIZE / LAYER)))
    z_vals = [LAYER * (i + 1) + Z_OFFSET for i in range(layers)]

    w.raw("; Light test cube for Ender 3 Pro / OctoPrint")
    w.raw(f"; {SIZE:g}mm cube, layer {LAYER}mm, {WALLS} walls, hollow, {BOTTOM} bottom / {TOP} top")
    w.raw(f"; Z_OFFSET={Z_OFFSET}mm added to every layer (safer first-layer clearance)")
    w.raw(f"; Nozzle {NOZZLE_TEMP}C bed {BED_TEMP}C — PLA assumed")
    w.raw(";FLAVOR:Marlin")
    w.raw(f"M140 S{BED_TEMP}")
    w.raw(f"M104 S{NOZZLE_TEMP}")
    w.raw(f"M190 S{BED_TEMP}")
    w.raw(f"M109 S{NOZZLE_TEMP}")
    w.raw("G28 ; home")
    w.raw("G90")
    w.raw("M82")
    w.raw("G92 E0")
    w.raw("G1 Z2 F600")

    # prime line (also raised by Z_OFFSET)
    w.move(x=15, y=20, z=LAYER + Z_OFFSET, f=TRAVEL * 60)
    w.e = 0.0
    w.raw("G92 E0")
    w.extrude_to(15, 180, FIRST * 60)
    w.retract()
    w.raw("G92 E0")
    w.e = 0.0

    for i, z in enumerate(z_vals):
        speed = FIRST * 60 if i == 0 else PRINT * 60
        w.move(z=z, f=600)
        w.raw(f";LAYER:{i} Z={z:.2f}")
        for wall in range(WALLS):
            inset = LINE_W / 2 + wall * LINE_W
            w.rect(x0 + inset, y0 + inset, x1 - inset, y1 - inset, speed)
        if i < BOTTOM or i >= layers - TOP:
            inset = LINE_W * WALLS
            angle = 0 if i % 2 == 0 else 90
            w.solid_fill(x0 + inset, y0 + inset, x1 - inset, y1 - inset, speed, angle)

    w.raw("; end")
    w.retract()
    w.move(z=w.z + 10, f=600)
    w.move(x=0, y=BED_D - 10, f=TRAVEL * 60)
    w.raw("M104 S0")
    w.raw("M140 S0")
    w.raw("M84")
    vol = (w.e + RETRACT) * math.pi * (FILAMENT_D / 2) ** 2 / 1000
    w.raw(f"; approx filament E={w.e + RETRACT:.1f} mm (~{vol:.2f} cm3 / ~{vol * 1.24:.2f} g PLA)")
    return "\n".join(w.lines) + "\n"


def write_stl_box() -> None:
    s = SIZE
    verts = [
        (0, 0, 0),
        (s, 0, 0),
        (s, s, 0),
        (0, s, 0),
        (0, 0, s),
        (s, 0, s),
        (s, s, s),
        (0, s, s),
    ]
    faces = [
        (0, 1, 2),
        (0, 2, 3),
        (4, 6, 5),
        (4, 7, 6),
        (0, 4, 5),
        (0, 5, 1),
        (1, 5, 6),
        (1, 6, 2),
        (2, 6, 7),
        (2, 7, 3),
        (3, 7, 4),
        (3, 4, 0),
    ]
    lines = ["solid test_cube"]
    for a, b, c in faces:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        for i in (a, b, c):
            x, y, z = verts[i]
            lines.append(f"      vertex {x:.3f} {y:.3f} {z:.3f}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid test_cube")
    (HERE / "test-cube.stl").write_text("\n".join(lines) + "\n")


def main() -> None:
    gcode = build()
    out = HERE / "test-cube.gcode"
    out.write_text(gcode)
    write_stl_box()
    print(f"Wrote {out} ({len(gcode.splitlines())} lines)")
    print(f"Wrote {HERE / 'test-cube.stl'}")
    for line in gcode.splitlines():
        if line.startswith("; approx"):
            print(line)


if __name__ == "__main__":
    main()
