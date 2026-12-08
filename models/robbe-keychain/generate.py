#!/usr/bin/env python3
"""Build a flat, support-free keychain STL with a name raised on the face.

The tag is a pill. Letters stand 1.2 mm proud of a 3.0 mm base so a slicer
can change filament at 3.0 mm. The ring hole is at the left end.

    pip install fonttools shapely numpy pillow manifold3d
    python3 generate.py
    python3 generate.py "Robbe"
"""

from __future__ import annotations

import math
import struct
import sys
from pathlib import Path

import numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from manifold3d import CrossSection, Error, Manifold
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.affinity import scale as scale_geom
from shapely.affinity import translate as translate_geom
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Rounded Bold.ttf",
)

# Tuned for a 0.4 mm nozzle and 0.20 mm layers.
HEIGHT = 22.0
BASE = 3.0
RELIEF = 1.2
HOLE_D = 5.2
MIN_WALL = 2.4
HOLE_GAP = 3.8
RIGHT_CLEAR = 9.0
TARGET_TEXT_H = 13.0
TRACKING_EM = 0.025
CURVE_TOLERANCE = 4.0  # font units
OPTICAL_LIFT = 0.35  # mm; lowercase with ascenders sits a touch low otherwise


def signed_area(points) -> float:
    area = 0.0
    for i, (x1, y1) in enumerate(points):
        x2, y2 = points[(i + 1) % len(points)]
        area += x1 * y2 - x2 * y1
    return area / 2.0


def flatten_quad(p0, p1, p2, tol):
    pts = []

    def rec(a, b, c, depth):
        mid = ((a[0] + 2 * b[0] + c[0]) / 4, (a[1] + 2 * b[1] + c[1]) / 4)
        chord = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        if depth > 10 or math.hypot(mid[0] - chord[0], mid[1] - chord[1]) <= tol:
            pts.append(c)
            return
        ab = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        bc = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
        abc = ((ab[0] + bc[0]) / 2, (ab[1] + bc[1]) / 2)
        rec(a, ab, abc, depth + 1)
        rec(abc, bc, c, depth + 1)

    rec(p0, p1, p2, 0)
    return pts


def flatten_cubic(p0, p1, p2, p3, tol):
    pts = [p0]

    def rec(a, b, c, d, depth):
        ab = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        bc = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
        cd = ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)
        abc = ((ab[0] + bc[0]) / 2, (ab[1] + bc[1]) / 2)
        bcd = ((bc[0] + cd[0]) / 2, (bc[1] + cd[1]) / 2)
        mid = ((abc[0] + bcd[0]) / 2, (abc[1] + bcd[1]) / 2)
        chord = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2)
        if depth > 10 or math.hypot(mid[0] - chord[0], mid[1] - chord[1]) <= tol:
            pts.append(d)
            return
        rec(a, ab, abc, mid, depth + 1)
        rec(mid, bcd, cd, d, depth + 1)

    rec(p0, p1, p2, p3, 0)
    return pts


class FlattenPen(BasePen):
    def __init__(self, glyphset, tolerance):
        super().__init__(glyphset)
        self.tolerance = tolerance
        self.contours = []
        self._pts = []

    def _moveTo(self, p):
        if self._pts:
            self.contours.append(self._pts)
        self._pts = [p]

    def _lineTo(self, p):
        self._pts.append(p)

    def _qCurveToOne(self, p1, p2):
        self._pts.extend(flatten_quad(self._pts[-1], p1, p2, self.tolerance))

    def _curveToOne(self, p1, p2, p3):
        self._pts.extend(flatten_cubic(self._pts[-1], p1, p2, p3, self.tolerance)[1:])

    def _closePath(self):
        if self._pts:
            self.contours.append(self._pts)
            self._pts = []

    def _endPath(self):
        self._closePath()


def clean_ring(points, min_step):
    cleaned = []
    for x, y in points:
        point = (float(x), float(y))
        if not cleaned or math.hypot(point[0] - cleaned[-1][0], point[1] - cleaned[-1][1]) >= min_step:
            cleaned.append(point)
    if len(cleaned) > 2 and math.hypot(cleaned[0][0] - cleaned[-1][0], cleaned[0][1] - cleaned[-1][1]) < min_step:
        cleaned.pop()
    return cleaned


def contours_to_polygons(contours):
    rings = [clean_ring(c, 0.8) for c in contours]
    rings = [r for r in rings if len(r) >= 3 and abs(signed_area(r)) > 20]
    polygons = []
    for index, ring in enumerate(rings):
        outer = True
        for other_index, other in enumerate(rings):
            if index == other_index or abs(signed_area(other)) <= abs(signed_area(ring)):
                continue
            if Polygon(other).contains(Point(ring[0])):
                outer = False
                break
        if not outer:
            continue
        holes = []
        for other_index, other in enumerate(rings):
            if other_index == index:
                continue
            if Polygon(ring).contains(Point(other[0])):
                holes.append(other)
        polygons.append(orient(Polygon(ring, holes), sign=1.0))
    if not polygons:
        return Polygon()
    merged = unary_union(polygons)
    if merged.geom_type == "Polygon":
        return orient(merged, sign=1.0)
    return merged


def kerning(font, left, right) -> float:
    table = font.get("kern")
    if table is None:
        return 0.0
    for subtable in table.kernTables:
        value = getattr(subtable, "kernTable", {}).get((left, right))
        if value:
            return float(value)
    return 0.0


def load_font():
    for path in FONT_CANDIDATES:
        if Path(path).is_file():
            return TTFont(path), path
    raise SystemExit("No Arial Rounded Bold or Arial Bold font found.")


def layout_word(font, text: str):
    glyphset = font.getGlyphSet()
    cmap = font.getBestCmap()
    missing = [ch for ch in text if ord(ch) not in cmap]
    if missing:
        raise SystemExit(f"Font has no glyph for: {''.join(missing)}")
    tracking = TRACKING_EM * font["head"].unitsPerEm
    cursor = 0.0
    previous = None
    parts = []
    for ch in text:
        name = cmap[ord(ch)]
        if previous is not None:
            cursor += kerning(font, previous, name)
        pen = FlattenPen(glyphset, CURVE_TOLERANCE)
        glyphset[name].draw(pen)
        moved = []
        for contour in pen.contours:
            moved.append([(x + cursor, y) for x, y in contour])
        if moved:
            parts.append(contours_to_polygons(moved))
        cursor += glyphset[name].width + tracking
        previous = name
    word = unary_union([p for p in parts if not p.is_empty])
    if word.is_empty:
        raise SystemExit(f"Could not build outlines for {text!r}.")
    return word


def stadium(length: float, height: float, segments: int = 96) -> Polygon:
    radius = height / 2.0
    left = (radius, radius)
    right = (length - radius, radius)
    points = []
    for i in range(segments + 1):
        angle = math.pi / 2 + math.pi * i / segments
        points.append((left[0] + radius * math.cos(angle), left[1] + radius * math.sin(angle)))
    for i in range(segments + 1):
        angle = -math.pi / 2 + math.pi * i / segments
        points.append((right[0] + radius * math.cos(angle), right[1] + radius * math.sin(angle)))
    shape = Polygon(points).buffer(0)
    return orient(shape, sign=1.0)


def polygons_of(geom):
    if geom.is_empty:
        return []
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type == "MultiPolygon":
        return list(geom.geoms)
    if geom.geom_type == "GeometryCollection":
        found = []
        for piece in geom.geoms:
            found.extend(polygons_of(piece))
        return found
    return []


def geometry_rings(geom, step: float):
    rings = []
    simplified = geom.simplify(step, preserve_topology=True)
    for poly in polygons_of(simplified):
        poly = orient(poly, sign=1.0)
        outer = clean_ring(list(poly.exterior.coords)[:-1], step * 0.5)
        if len(outer) >= 3:
            rings.append(outer)
        for hole in poly.interiors:
            ring = clean_ring(list(hole.coords)[:-1], step * 0.5)
            if len(ring) < 3:
                continue
            if signed_area(ring) > 0:
                ring.reverse()
            rings.append(ring)
    return rings


def extrude(geom, height: float) -> Manifold:
    rings = geometry_rings(geom, 0.04)
    if not rings:
        raise SystemExit("Nothing to extrude.")
    return CrossSection(rings).extrude(height)


def design(name: str):
    font, font_path = load_font()
    word = layout_word(font, name)
    minx, miny, maxx, maxy = word.bounds
    native_h = maxy - miny
    native_w = maxx - minx
    scale = TARGET_TEXT_H / native_h
    text_w = native_w * scale
    text_h = native_h * scale

    hole_r = HOLE_D / 2.0
    hole_cx = MIN_WALL + hole_r
    text_left = hole_cx + hole_r + HOLE_GAP
    length = text_left + text_w + RIGHT_CLEAR
    if length < HEIGHT + 10:
        length = HEIGHT + 10

    text_bottom = (HEIGHT - text_h) / 2.0 + OPTICAL_LIFT
    placed = scale_geom(word, scale, scale, origin=(0, 0))
    bx0, by0, _, _ = placed.bounds
    placed = translate_geom(placed, text_left - bx0, text_bottom - by0)

    body = stadium(length, HEIGHT)
    hole_pt = Point(hole_cx, HEIGHT / 2.0)
    wall = body.boundary.distance(hole_pt) - hole_r
    if wall < 2.0:
        raise SystemExit(f"Hole wall is only {wall:.2f} mm.")
    if not placed.within(body.buffer(-1.6)):
        raise SystemExit("Letters collide with the outline. Reduce TARGET_TEXT_H.")

    base_2d = body.difference(hole_pt.buffer(hole_r, quad_segs=48))
    base = extrude(base_2d, BASE)
    letters = extrude(placed, RELIEF).translate((0, 0, BASE))
    solid = base + letters
    if solid.status() != Error.NoError:
        raise SystemExit(f"Boolean failed: {solid.status()}")

    return {
        "name": name,
        "font": font_path,
        "solid": solid,
        "body": body,
        "letters": placed,
        "length": length,
        "height": HEIGHT,
        "base": BASE,
        "relief": RELIEF,
        "hole_d": HOLE_D,
        "hole_center": (hole_cx, HEIGHT / 2.0),
        "hole_r": hole_r,
        "wall": wall,
        "text_h": text_h,
        "text_w": text_w,
    }


def write_stl(path: Path, solid: Manifold):
    mesh = solid.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    p0, p1, p2 = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    normals = np.cross(p1 - p0, p2 - p0)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    lengths[lengths == 0] = 1
    normals = (normals / lengths).astype(np.float32)
    dtype = np.dtype(
        [
            ("n", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ]
    )
    records = np.zeros(len(tris), dtype=dtype)
    records["n"] = normals
    records["v0"] = p0.astype(np.float32)
    records["v1"] = p1.astype(np.float32)
    records["v2"] = p2.astype(np.float32)
    header = b"robbe keychain - millimeters, letters facing up"
    with path.open("wb") as handle:
        handle.write(header[:80].ljust(80, b"\0"))
        handle.write(struct.pack("<I", len(tris)))
        handle.write(records.tobytes())
    return len(tris)


def ring_path(ring, height):
    commands = []
    for index, (x, y) in enumerate(ring):
        sx, sy = x, height - y
        commands.append(("M" if index == 0 else "L") + f"{sx:.3f},{sy:.3f}")
    commands.append("Z")
    return " ".join(commands)


def write_svg(path: Path, spec):
    length, height = spec["length"], spec["height"]
    body_rings = geometry_rings(spec["body"], 0.05)
    letter_rings = geometry_rings(spec["letters"], 0.04)
    hole_x, hole_y = spec["hole_center"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{length:.2f}mm" height="{height:.2f}mm" viewBox="0 0 {length:.3f} {height:.3f}">',
        "<rect width='100%' height='100%' fill='#e8e2d8'/>",
        f"<path fill='#2b2f36' fill-rule='evenodd' d=\"{' '.join(ring_path(r, height) for r in body_rings)}\"/>",
        f"<path fill='#f4f0e7' fill-rule='evenodd' d=\"{' '.join(ring_path(r, height) for r in letter_rings)}\"/>",
        f"<circle cx='{hole_x:.3f}' cy='{height - hole_y:.3f}' r='{spec['hole_r']:.3f}' fill='#e8e2d8'/>",
        "</svg>",
    ]
    path.write_text("\n".join(parts), encoding="utf-8")


def _polys(geom):
    return polygons_of(geom.buffer(0))


def render_top(path: Path, spec):
    ppm = 56
    pad = 36
    caption_h = 92
    length, height = spec["length"], spec["height"]
    width_px = int(length * ppm) + pad * 2
    height_px = int(height * ppm) + pad * 2 + caption_h
    image = Image.new("RGB", (width_px, height_px), "#e8e2d8")
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)

    def xy(x, y, dx=0.0, dy=0.0):
        return ((x + dx) * ppm + pad, (height - (y + dy)) * ppm + pad)

    def draw_shape(target, geom, fill, dx=0.0, dy=0.0):
        for poly in _polys(geom):
            target.polygon([xy(x, y, dx, dy) for x, y in poly.exterior.coords], fill=fill)
            for hole in poly.interiors:
                target.polygon([xy(x, y, dx, dy) for x, y in hole.coords], fill=None)

    draw_shape(shadow_draw, spec["body"], (30, 26, 22, 70), 0.55, -0.45)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    image.paste(Image.alpha_composite(image.convert("RGBA"), shadow).convert("RGB"))
    draw = ImageDraw.Draw(image)
    draw_shape(draw, spec["body"], "#2c3038")
    for poly in _polys(spec["letters"]):
        draw.polygon([xy(x, y) for x, y in poly.exterior.coords], fill="#f6f2ea")
        for hole in poly.interiors:
            draw.polygon([xy(x, y) for x, y in hole.coords], fill="#2c3038")
    hx, hy = spec["hole_center"]
    draw.ellipse(
        [xy(hx - spec["hole_r"], hy + spec["hole_r"]), xy(hx + spec["hole_r"], hy - spec["hole_r"])],
        fill="#e8e2d8",
    )
    _caption(
        draw,
        width_px,
        height_px,
        spec,
        "Top view, letters up",
    )
    image.save(path, "PNG")


def _caption(draw, width, height, spec, subtitle):
    font_path = "/System/Library/Fonts/Supplemental/Avenir.ttc"
    if not Path(font_path).is_file():
        font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
    title_font = ImageFont.truetype(font_path, 28, index=1 if font_path.endswith(".ttc") else 0)
    body_font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
    title = spec["name"]
    line = (
        f"{spec['length']:.1f} × {spec['height']:.1f} × {spec['base'] + spec['relief']:.1f} mm"
        f"     hole {spec['hole_d']:.1f} mm     letters +{spec['relief']:.1f} mm"
    )
    note = f"{subtitle}  ·  color change at {spec['base']:.1f} mm"
    y = height - 84
    ink = "#2a2724"
    muted = "#5e584f"
    draw.text((36, y), title, font=title_font, fill=ink)
    draw.text((36, y + 34), line, font=body_font, fill=ink)
    draw.text((36, y + 58), note, font=body_font, fill=muted)


def render_shaded(path: Path, spec):
    mesh = spec["solid"].to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    center = (verts.min(axis=0) + verts.max(axis=0)) / 2.0
    center[2] = 0.0
    verts = verts - center

    azimuth = math.radians(-118)
    elevation = math.radians(58)
    eye = np.array(
        [
            math.cos(elevation) * math.cos(azimuth),
            math.cos(elevation) * math.sin(azimuth),
            math.sin(elevation),
        ]
    )
    forward = -eye
    up = np.array([0.0, 0.0, 1.0])
    right = np.cross(forward, up)
    right /= np.linalg.norm(right)
    true_up = np.cross(right, forward)
    light = eye + np.array([-0.25, 0.15, 0.45])
    light /= np.linalg.norm(light)

    cam = np.column_stack((verts @ right, verts @ true_up, verts @ forward))
    p0, p1, p2 = cam[tris[:, 0]], cam[tris[:, 1]], cam[tris[:, 2]]
    world_n = np.cross(verts[tris[:, 1]] - verts[tris[:, 0]], verts[tris[:, 2]] - verts[tris[:, 0]])
    nlen = np.linalg.norm(world_n, axis=1, keepdims=True)
    nlen[nlen == 0] = 1
    world_n /= nlen
    front = world_n @ eye > 0.02
    zmean = verts[tris].mean(axis=1)[:, 2]
    depth = (p0[:, 2] + p1[:, 2] + p2[:, 2]) / 3.0
    lit = np.clip(world_n @ light, 0.0, 1.0)

    scale_px = 2
    canvas_w, canvas_h = 1500 * scale_px, 980 * scale_px
    caption = 110 * scale_px
    usable_h = canvas_h - caption - 80 * scale_px
    xy = cam[:, :2]
    minx, miny = xy.min(axis=0)
    maxx, maxy = xy.max(axis=0)
    fit = min((canvas_w - 160 * scale_px) / (maxx - minx), usable_h / (maxy - miny))
    origin_x = (canvas_w - (maxx - minx) * fit) / 2 - minx * fit
    origin_y = 50 * scale_px + (maxy * fit)

    def screen(points):
        sx = points[:, 0] * fit + origin_x
        sy = origin_y - points[:, 1] * fit
        return np.column_stack((sx, sy))

    image = Image.new("RGBA", (canvas_w, canvas_h), (232, 226, 216, 255))
    shadow_layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    body = spec["body"]
    body_xy = np.array(body.exterior.coords, dtype=np.float64)
    body_xy -= center[:2]
    body_cam = np.column_stack((body_xy @ right[:2], body_xy @ true_up[:2]))
    shadow_pts = screen(body_cam)
    shadow_pts[:, 0] += 14 * scale_px
    shadow_pts[:, 1] += 22 * scale_px
    shadow_draw.polygon([tuple(p) for p in shadow_pts], fill=(40, 32, 24, 80))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(18 * scale_px))
    image = Image.alpha_composite(image, shadow_layer)
    draw = ImageDraw.Draw(image)

    order = np.argsort(-depth)
    base_top = np.array([46, 50, 58])
    base_side = np.array([28, 30, 36])
    letter_top = np.array([246, 242, 234])
    letter_side = np.array([214, 206, 194])
    for index in order:
        if not front[index]:
            continue
        normal = world_n[index]
        ndotl = float(lit[index])
        raised = zmean[index] > spec["base"] + spec["relief"] * 0.45
        if normal[2] > 0.72:
            color = letter_top if raised else base_top
            intensity = (0.84 if raised else 0.62) + (0.16 if raised else 0.38) * ndotl
        else:
            color = letter_side if zmean[index] > spec["base"] + 0.2 else base_side
            intensity = 0.28 + 0.72 * ndotl
        shaded = tuple(int(max(0, min(255, c * intensity))) for c in color)
        poly = screen(np.vstack((p0[index, :2], p1[index, :2], p2[index, :2])))
        draw.polygon([tuple(p) for p in poly], fill=shaded)

    preview = image.resize((canvas_w // scale_px, canvas_h // scale_px), Image.Resampling.LANCZOS).convert("RGB")
    _caption(ImageDraw.Draw(preview), preview.width, preview.height, spec, "Print flat on the bed")
    preview.save(path, "PNG")


def min_width(geom) -> float:
    lo, hi = 0.0, 3.0
    for _ in range(14):
        mid = (lo + hi) / 2
        if geom.buffer(-mid).is_empty:
            hi = mid
        else:
            lo = mid
    return lo * 2


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "robbe"
    if any(ord(ch) < 32 for ch in name) or len(name) > 16 or not name.strip():
        raise SystemExit("Pass a short name, for example: python3 generate.py robbe")
    spec = design(name.strip())
    stl_path = HERE / "robbe-keychain.stl"
    triangles = write_stl(stl_path, spec["solid"])
    write_svg(HERE / "robbe-keychain.svg", spec)
    render_top(HERE / "preview-top.png", spec)
    render_shaded(HERE / "preview.png", spec)
    solid = spec["solid"]
    openings = []
    for poly in polygons_of(spec["letters"]):
        for ring in poly.interiors:
            openings.append(min_width(Polygon(ring)))
    print(f"name:        {spec['name']}")
    print(f"font:        {spec['font']}")
    print(f"size:        {spec['length']:.1f} x {spec['height']:.1f} x {spec['base'] + spec['relief']:.1f} mm")
    print(f"letters:     {spec['text_w']:.1f} x {spec['text_h']:.1f} mm, raised {spec['relief']:.1f} mm")
    print(f"hole:        {spec['hole_d']:.1f} mm, wall {spec['wall']:.1f} mm")
    print(f"stroke:      {min_width(spec['letters']):.2f} mm")
    print(f"counters:    {min(openings):.2f} mm" if openings else "counters:    none")
    print(f"volume:      {solid.volume() / 1000:.2f} cm^3")
    print(f"triangles:   {triangles}")
    print(f"genus:       {solid.genus()}")
    print(f"stl:         {stl_path}")


if __name__ == "__main__":
    main()
