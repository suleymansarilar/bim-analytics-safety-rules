# -*- coding: utf-8 -*-
# dxf_to_rooms_csv.py
# Convert DXF rooms (LWPOLYLINE / POLYLINE / HATCH) + room names (TEXT/MTEXT) to rooms.csv

import sys
import csv
import math
import re
from pathlib import Path
from typing import Optional, List, Tuple

import ezdxf
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union, polygonize


# ------------------------ type inference ------------------------

def infer_type_from_name(name: str) -> str:
    n = (name or "").lower()
    if any(k in n for k in ["asansor", "elevator"]): return "elevator"
    if any(k in n for k in ["salon", "oturma", "living", "livingroom"]): return "livingroom"
    if any(k in n for k in ["koridor", "hol", "hall", "corridor", "antre", "vestiyer"]): return "corridor"
    if any(k in n for k in ["banyo", "wc", "toilet", "restroom", "lavabo"]): return "bathroom"
    if any(k in n for k in ["mutfak", "kitchen"]): return "kitchen"
    if any(k in n for k in ["merdiven", "stair"]): return "stair"
    if any(k in n for k in ["ortak alan", "common"]): return "common_area"
    if any(k in n for k in ["yatak", "bedroom"]): return "bedroom"
    if any(k in n for k in ["balkon", "balcony"]): return "balcony"
    if any(k in n for k in ["kiler", "depo", "storage"]): return "storage"
    if any(k in n for k in ["camasir", "laundry"]): return "laundry"
    if "oda" in n or "room" in n: return "room"
    return "unknown"


# ------------------------ name filters ------------------------

def _normalize_raw_text(raw: str) -> str:
    s = (raw or "").strip().lower()
    s = s.replace("m²", "m2")
    s = re.sub(r"\s+", " ", s)
    return s

def is_area_label(txt: str) -> bool:
    t = _normalize_raw_text(txt)
    # e.g., "2.46 m2", "6 m2", "7.95m2"
    return bool(re.fullmatch(r"[0-9]+(\.[0-9]+)?\s*m2", t))

def is_material_note(txt: str) -> bool:
    t = _normalize_raw_text(txt)
    # lines starting with Taban/Tavan/Duvar (+ optional ':')
    if re.match(r"^(taban|tavan|duvar)\b[: ]?", t):
        return True
    noise = ["seramik", "plastik boya", "boya", "karo", "kaplama", "epoksi", "siva", "beton"]
    return any(w in t for w in noise)


# ------------------------ geometry helpers ------------------------

def lwpolyline_to_polygon(e) -> Optional[Polygon]:
    if not e.closed:
        return None
    pts = [(p[0], p[1]) for p in e.get_points()]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    try:
        poly = Polygon(pts)
        return poly if poly.is_valid and poly.area > 0 else None
    except Exception:
        return None

def polyline_to_polygon(e) -> Optional[Polygon]:
    if not e.is_closed:
        return None
    try:
        pts = [(v.dxf.location[0], v.dxf.location[1]) for v in e.vertices]  # type: ignore[attr-defined]
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts = pts[:-1]
        poly = Polygon(pts)
        return poly if poly.is_valid and poly.area > 0 else None
    except Exception:
        return None

def _approx_arc(cx, cy, r, start_angle, end_angle, segments=16):
    # start/end in radians
    if end_angle < start_angle:
        end_angle += 2 * math.pi
    step = (end_angle - start_angle) / max(1, segments)
    pts = []
    a = start_angle
    for _ in range(max(1, segments) + 1):
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        a += step
    return pts

def hatch_to_polygons(hatch) -> List[Polygon]:
    """Build shapely Polygons from HATCH boundary paths (polyline path + line/arc edges)."""
    polys: List[Polygon] = []
    try:
        for path in hatch.paths:
            rings: List[List[Tuple[float, float]]] = []

            # polyline path (with bulge)
            if getattr(path, "has_polyline_path", False):
                verts = getattr(path, "polyline_path", None)
                if verts and getattr(verts, "vertices", None):
                    pts: List[Tuple[float, float]] = []
                    vlist = list(verts.vertices)  # (x, y, bulge)
                    n = len(vlist)
                    for i in range(n):
                        x1, y1, bulge = vlist[i]
                        x2, y2, _ = vlist[(i + 1) % n]
                        pts.append((x1, y1))
                        if bulge and bulge != 0:
                            theta = 4 * math.atan(bulge)
                            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                            dx, dy = x2 - x1, y2 - y1
                            chord = math.hypot(dx, dy)
                            if chord > 0:
                                r = (chord / 2) / math.sin(abs(theta) / 2)
                                nx, ny = -dy / chord, dx / chord
                                s = r - (chord / 2) / math.tan(abs(theta) / 2)
                                cx, cy = mx + (s if bulge > 0 else -s) * nx, my + (s if bulge > 0 else -s) * ny
                                a1 = math.atan2(y1 - cy, x1 - cx)
                                a2 = math.atan2(y2 - cy, x2 - cx)
                                pts.extend(_approx_arc(cx, cy, r, a1, a2, segments=8))
                    if len(pts) >= 3:
                        try:
                            poly = Polygon(pts)
                            if poly.is_valid and poly.area > 0:
                                rings.append(pts)
                        except Exception:
                            pass

            # edges (LineEdge/ArcEdge)
            if getattr(path, "has_edges", False):
                segs: List[Tuple[float, float]] = []
                for e in path.edges:
                    et = getattr(e, "EDGE_TYPE", None)
                    if et == "LineEdge":
                        segs.append((e.start[0], e.start[1]))
                    elif et == "ArcEdge":
                        cx, cy = e.center[0], e.center[1]
                        r = e.radius
                        a1 = math.radians(e.start_angle)
                        a2 = math.radians(e.end_angle)
                        segs.extend(_approx_arc(cx, cy, r, a1, a2, segments=12))
                if getattr(path, "edges", None) and hasattr(path.edges[-1], "end"):
                    segs.append((path.edges[-1].end[0], path.edges[-1].end[1]))
                if len(segs) >= 3:
                    try:
                        poly = Polygon(segs)
                        if poly.is_valid and poly.area > 0:
                            rings.append(segs)
                    except Exception:
                        pass

            for rpts in rings:
                try:
                    poly = Polygon(rpts)
                    if poly.is_valid and poly.area > 0:
                        polys.append(poly)
                except Exception:
                    continue
    except Exception:
        pass
    return polys


# ------------------------ name resolver ------------------------

def nearest_text_name(texts, centroid: Point, max_dist=5.0) -> str:
    """Prefer non‑material/non‑area labels; fall back to any text if none."""
    best_name = ""
    best_d = 1e9

    # first pass: skip material/area lines
    for t in texts:
        try:
            x, y = float(t.dxf.insert[0]), float(t.dxf.insert[1])
            d = centroid.distance(Point(x, y))
            if d <= max_dist:
                raw = str(t.dxf.text) if hasattr(t.dxf, "text") else str(t.plain_text())
                if is_material_note(raw) or is_area_label(raw):
                    continue
                if d < best_d:
                    best_name = raw.strip()
                    best_d = d
        except Exception:
            continue

    if best_name:
        return best_name

    # fallback: nearest any text
    best_name = ""
    best_d = 1e9
    for t in texts:
        try:
            x, y = float(t.dxf.insert[0]), float(t.dxf.insert[1])
            d = centroid.distance(Point(x, y))
            if d <= max_dist and d < best_d:
                raw = str(t.dxf.text) if hasattr(t.dxf, "text") else str(t.plain_text())
                best_name = raw.strip()
                best_d = d
        except Exception:
            continue

    return best_name


# ------------------------ main ------------------------

def main():
    if len(sys.argv) < 3:
        print("Usage: python dxf_to_rooms_csv.py <input_dxf> <output_csv> "
              "[--room-layer LAYER] [--polyline-layer LAYER] [--hatch-layer LAYER] "
              "[--text-layer LAYER] [--default-height 2.60] [--level L1] [--text-max-dist 5.0]")
        sys.exit(1)

    in_dxf = Path(sys.argv[1])
    out_csv = Path(sys.argv[2])

    # text pickup radius default (meters)
    text_max_dist = 5.0

    room_layer = None           # LWPOLYLINE layer
    polyline_layer = None       # POLYLINE layer
    hatch_layer = None          # HATCH layer
    text_layer = "TEXT"
    default_height = 2.60
    level_value = "L1"

    # parse CLI options
    for i, arg in enumerate(sys.argv):
        if arg == "--room-layer" and i + 1 < len(sys.argv):
            room_layer = sys.argv[i + 1]
        if arg == "--polyline-layer" and i + 1 < len(sys.argv):
            polyline_layer = sys.argv[i + 1]
        if arg == "--hatch-layer" and i + 1 < len(sys.argv):
            hatch_layer = sys.argv[i + 1]
        if arg == "--text-layer" and i + 1 < len(sys.argv):
            text_layer = sys.argv[i + 1]
        if arg == "--default-height" and i + 1 < len(sys.argv):
            default_height = float(sys.argv[i + 1])
        if arg == "--level" and i + 1 < len(sys.argv):
            level_value = sys.argv[i + 1]
        if arg == "--text-max-dist" and i + 1 < len(sys.argv):
            text_max_dist = float(sys.argv[i + 1])

    doc = ezdxf.readfile(str(in_dxf))
    msp = doc.modelspace()

    # collect polygons
    polygons: List[Polygon] = []

    # LWPOLYLINE
    if room_layer is not None:
        for e in msp.query("LWPOLYLINE"):
            try:
                if e.dxf.layer == room_layer:
                    p = lwpolyline_to_polygon(e)
                    if p: polygons.append(p)
            except Exception:
                continue

    # POLYLINE
    if polyline_layer is not None:
        for e in msp.query("POLYLINE"):
            try:
                if e.dxf.layer == polyline_layer:
                    p = polyline_to_polygon(e)
                    if p: polygons.append(p)
            except Exception:
                continue

    # HATCH
    if hatch_layer is not None:
        for e in msp.query("HATCH"):
            try:
                if e.dxf.layer == hatch_layer:
                    polygons.extend(hatch_to_polygons(e))
            except Exception:
                continue

    # collect texts for names
    texts = []
    for e in msp.query("TEXT"):
        if e.dxf.layer == text_layer:
            texts.append(e)
    for e in msp.query("MTEXT"):
        if e.dxf.layer == text_layer:
            texts.append(e)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["room_id","level","name","type","area_m2","height_m","volume_m3","floor_z","ceiling_z"])

        for idx, poly in enumerate(polygons, start=1):
            if not isinstance(poly, Polygon) or poly.area <= 0:
                continue
            centroid = poly.centroid
            name = nearest_text_name(texts, centroid, max_dist=text_max_dist)
            rtype = infer_type_from_name(name)
            area_m2 = float(poly.area)  # assume meters
            w.writerow([
                f"DXF_{idx:04d}", level_value, name, rtype,
                f"{area_m2:.3f}", f"{default_height:.3f}", "", "", ""
            ])

    print(f"Wrote: {out_csv}")


if __name__ == "__main__":
    main()