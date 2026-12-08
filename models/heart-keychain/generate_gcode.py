#!/usr/bin/env python3
"""30 mm heart keychain, 5 mm thick (0.5 cm), with ring hole — Ender 3 Pro G-code."""

from __future__ import annotations

import math
from pathlib import Path

HERE = Path(__file__).resolve().parent

FILAMENT_D = 1.75
LAYER = 0.28
Z_OFFSET = 0.25
LINE_W = 0.45
WIDTH = 30.0  # mm (3 cm)
THICKNESS = 5.0  # mm (0.5 cm)
HOLE_D = 4.0
HOLE_MARGIN = 2.2  # from top tip area inward
WALLS = 2
BOTTOM = 3
TOP = 2
NOZZLE_TEMP = 200
BED_TEMP = 60
TRAVEL = 150.0
PRINT = 45.0
FIRST = 22.0
RETRACT = 5.0
RETRACT_SPEED = 40.0
BED_W = 220.0
BED_D = 220.0


def e_per_mm() -> float:
    return (LINE_W * LAYER) / (math.pi * (FILAMENT_D / 2) ** 2)


def fmt(n: float) -> str:
    return f"{n:.4f}".rstrip("0").rstrip(".")


def heart_points(n: int = 120) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        pts.append((x, y))
    return pts


def scale_to_width(pts: list[tuple[float, float]], width: float) -> list[tuple[float, float]]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    scale = width / (maxx - minx)
    out = [((x - minx) * scale, (y - miny) * scale) for x, y in pts]
    # center at origin of bbox
    xs = [p[0] for p in out]
    ys = [p[1] for p in out]
    cx = (min(xs) + max(xs)) / 2
    cy = (min(ys) + max(ys)) / 2
    return [(x - cx, y - cy) for x, y in out]


def inset_polygon(pts: list[tuple[float, float]], dist: float) -> list[tuple[float, float]]:
    """Simple radial inset toward centroid (good enough for convex-ish heart)."""
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    out: list[tuple[float, float]] = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        L = math.hypot(dx, dy) or 1.0
        out.append((x - dx / L * dist, y - dy / L * dist))
    return out


def circle_points(cx: float, cy: float, r: float, n: int = 48) -> list[tuple[float, float]]:
    return [
        (cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside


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

    def move(self, x=None, y=None, z=None, f=None) -> None:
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

    def poly(self, pts: list[tuple[float, float]], f: float, closed: bool = True) -> None:
        if not pts:
            return
        self.move(x=pts[0][0], y=pts[0][1], f=TRAVEL * 60)
        self.unretract()
        for x, y in pts[1:]:
            self.extrude_to(x, y, f)
        if closed:
            self.extrude_to(pts[0][0], pts[0][1], f)
        self.retract()

    def fill_region(
        self,
        outer: list[tuple[float, float]],
        hole: list[tuple[float, float]],
        hole_c: tuple[float, float],
        hole_r: float,
        f: float,
        horizontal: bool,
    ) -> None:
        xs = [p[0] for p in outer]
        ys = [p[1] for p in outer]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        spacing = LINE_W * 0.92
        hx, hy = hole_c

        def solid(x: float, y: float) -> bool:
            if not point_in_poly(x, y, outer):
                return False
            if math.hypot(x - hx, y - hy) <= hole_r + LINE_W * 0.4:
                return False
            return True

        if horizontal:
            y = miny + LINE_W
            flip = False
            while y <= maxy - LINE_W:
                # collect segments inside
                samples = []
                x = minx
                while x <= maxx:
                    samples.append((x, solid(x, y)))
                    x += LINE_W * 0.5
                # extract runs
                runs: list[tuple[float, float]] = []
                start = None
                for x, ok in samples:
                    if ok and start is None:
                        start = x
                    elif not ok and start is not None:
                        runs.append((start, x))
                        start = None
                if start is not None:
                    runs.append((start, maxx - LINE_W))
                if flip:
                    runs = list(reversed(runs))
                    runs = [(b, a) for a, b in runs]
                for a, b in runs:
                    if abs(b - a) < LINE_W:
                        continue
                    self.move(x=a, y=y, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(b, y, f)
                    self.retract()
                flip = not flip
                y += spacing
        else:
            x = minx + LINE_W
            flip = False
            while x <= maxx - LINE_W:
                samples = []
                y = miny
                while y <= maxy:
                    samples.append((y, solid(x, y)))
                    y += LINE_W * 0.5
                runs = []
                start = None
                for yv, ok in samples:
                    if ok and start is None:
                        start = yv
                    elif not ok and start is not None:
                        runs.append((start, yv))
                        start = None
                if start is not None:
                    runs.append((start, maxy - LINE_W))
                if flip:
                    runs = [(b, a) for a, b in reversed(runs)]
                for a, b in runs:
                    if abs(b - a) < LINE_W:
                        continue
                    self.move(x=x, y=a, f=TRAVEL * 60)
                    self.unretract()
                    self.extrude_to(x, b, f)
                    self.retract()
                flip = not flip
                x += spacing


def build() -> str:
    raw = scale_to_width(heart_points(160), WIDTH)
    # place on bed center
    ox, oy = BED_W / 2, BED_D / 2
    heart = [(x + ox, y + oy) for x, y in raw]

    # hole near top (max Y)
    top = max(heart, key=lambda p: p[1])
    hole_r = HOLE_D / 2
    hole_c = (top[0], top[1] - HOLE_MARGIN - hole_r)
    hole = circle_points(hole_c[0], hole_c[1], hole_r)

    layers = max(1, int(round(THICKNESS / LAYER)))
    z_vals = [LAYER * (i + 1) + Z_OFFSET for i in range(layers)]

    w = Writer()
    w.raw("; Heart keychain 30x~30 mm, 5 mm thick, ring hole")
    w.raw(f"; Z_OFFSET={Z_OFFSET} layer={LAYER} walls={WALLS}")
    w.raw(f"; PLA {NOZZLE_TEMP}/{BED_TEMP}")
    w.raw(";FLAVOR:Marlin")
    w.raw(f"M140 S{BED_TEMP}")
    w.raw(f"M104 S{NOZZLE_TEMP}")
    w.raw(f"M190 S{BED_TEMP}")
    w.raw(f"M109 S{NOZZLE_TEMP}")
    w.raw("G28")
    w.raw("G90")
    w.raw("M82")
    w.raw("G92 E0")
    w.raw("G1 Z2 F600")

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

        # outer walls
        poly = heart
        for wall in range(WALLS):
            if wall:
                poly = inset_polygon(poly, LINE_W)
            w.poly(poly, speed)

        # hole walls (outer then slightly larger for second wall = expand)
        hpoly = hole
        for wall in range(WALLS):
            r = hole_r + wall * LINE_W
            hpoly = circle_points(hole_c[0], hole_c[1], r)
            w.poly(hpoly, speed)

        if i < BOTTOM or i >= layers - TOP:
            fill_outer = inset_polygon(heart, LINE_W * WALLS)
            w.fill_region(
                fill_outer,
                hole,
                hole_c,
                hole_r + LINE_W * WALLS,
                speed,
                horizontal=(i % 2 == 0),
            )

    w.raw("; end")
    w.retract()
    w.move(z=w.z + 10, f=600)
    w.move(x=0, y=BED_D - 10, f=TRAVEL * 60)
    w.raw("M104 S0")
    w.raw("M140 S0")
    w.raw("M84")
    vol = (w.e + RETRACT) * math.pi * (FILAMENT_D / 2) ** 2 / 1000
    w.raw(f"; filament ~{w.e + RETRACT:.0f} mm / {vol:.2f} cm3 / ~{vol * 1.24:.1f} g PLA")
    return "\n".join(w.lines) + "\n"


def main() -> None:
    gcode = build()
    out = HERE / "heart-keychain.gcode"
    out.write_text(gcode)
    print(f"Wrote {out} ({len(gcode.splitlines())} lines)")
    for line in gcode.splitlines():
        if "filament" in line:
            print(line)


if __name__ == "__main__":
    main()
