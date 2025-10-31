# -*- coding: utf-8 -*-
import sys, csv, re
from pathlib import Path
from lxml import etree
import numpy as np

# ---------------- Namespaces ----------------
NS = {
    "gml":  "http://www.opengis.net/gml",
    "core": "http://www.opengis.net/citygml/2.0",
    "bldg": "http://www.opengis.net/citygml/building/2.0",
    "xlink":"http://www.w3.org/1999/xlink",
    "gen":  "http://www.opengis.net/citygml/generics/2.0",
}

# ---------------- Safe loader ----------------
def load_gml_safely(path: Path):
    text = path.read_text(encoding="utf-8")
    if "xmlns:schemaLocation" in text and "xsi:schemaLocation" not in text:
        text = text.replace("xmlns:schemaLocation", "xsi:schemaLocation")
        if 'xmlns:xsi="' not in text:
            text = text.replace(
                "<core:CityModel ",
                '<core:CityModel xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
            )
    parser = etree.XMLParser(recover=True, huge_tree=True, remove_comments=False)
    return etree.fromstring(text.encode("utf-8"), parser=parser)

# ---------------- Small helpers ----------------
def t(elem, xp):
    n = elem.find(xp, namespaces=NS)
    return (n.text.strip() if n is not None and n.text else None)

def d_attr(elem, key):
    n = elem.find(f'.//gen:doubleAttribute[@name="{key}"]/gen:value', namespaces=NS)
    if n is None or not n.text: return None
    try: return float(n.text.strip())
    except: return None

# ---------------- Geometry helpers ----------------
def collect_polys(root):
    m = {}
    for poly in root.findall(".//gml:Polygon", NS):
        gid = poly.get(f"{{{NS['gml']}}}id")
        if gid: m[gid] = poly
    return m

def xyz_from_poly(poly):
    coords = []
    for pos in poly.findall(".//gml:pos", NS):
        parts = pos.text.strip().split()
        if len(parts) >= 3:
            try: coords.append((float(parts[0]), float(parts[1]), float(parts[2])))
            except: pass
    if not coords:
        pl = poly.find(".//gml:posList", NS)
        if pl is not None and pl.text:
            nums = [float(v) for v in pl.text.strip().split()]
            for i in range(0, len(nums), 3):
                coords.append((nums[i], nums[i+1], nums[i+2]))
    return np.array(coords) if coords else None

def mean_z(poly):
    arr = xyz_from_poly(poly)
    return float(arr[:,2].mean()) if arr is not None and arr.size else None

def area_xy(poly):
    arr = xyz_from_poly(poly)
    if arr is None or arr.shape[0] < 3: return None
    x = arr[:,0]; y = arr[:,1]
    return float(0.5 * abs(np.dot(x, np.roll(y,-1)) - np.dot(y, np.roll(x,-1))))

# ---------------- Height/area from room ----------------
def extract_room_height_from_refs(room, id2poly):
    floors = room.findall(".//bldg:FloorSurface//gml:Polygon", NS)
    ceils  = room.findall(".//bldg:CeilingSurface//gml:Polygon", NS)
    floor_zs = [z for p in floors if (z:=mean_z(p)) is not None]
    ceil_zs  = [z for p in ceils  if (z:=mean_z(p)) is not None]
    all_zs = floor_zs + ceil_zs

    hrefs = [sm.get(f"{{{NS['xlink']}}}href") for sm in room.findall(".//gml:surfaceMember", NS)]
    hrefs = [h[1:] for h in hrefs if h and h.startswith("#")]
    for rid in hrefs:
        poly = id2poly.get(rid)
        if poly is None: continue
        z = mean_z(poly)
        if z is None: continue
        all_zs.append(z)
        lid = rid.lower()
        if any(k in lid for k in ("floor","taban")): floor_zs.append(z)
        if any(k in lid for k in ("ceiling","tavan","roof")): ceil_zs.append(z)

    if not all_zs: return None, None, None
    fz = min(floor_zs) if floor_zs else min(all_zs)
    cz = max(ceil_zs)  if ceil_zs  else max(all_zs)
    return max(0.0, float(cz - fz)), float(fz), float(cz)

def extract_floor_area_from_refs(room, id2poly):
    plan_area = d_attr(room, "planArea")
    if plan_area is not None: return plan_area

    candidates = room.findall(".//bldg:FloorSurface//gml:Polygon", NS)
    best, bz = None, None
    for p in candidates:
        z = mean_z(p)
        if z is None: continue
        if best is None or z < bz: best, bz = p, z
    if best is not None: return area_xy(best)

    hrefs = [sm.get(f"{{{NS['xlink']}}}href") for sm in room.findall(".//gml:surfaceMember", NS)]
    hrefs = [h[1:] for h in hrefs if h and h.startswith("#")]
    best, bz = None, None
    for rid in hrefs:
        poly = id2poly.get(rid)
        if poly is None: continue
        z = mean_z(poly)
        if z is None: continue
        if best is None or z < bz: best, bz = poly, z
    return area_xy(best) if best is not None else None

# ---------------- Type/level inference ----------------
def infer_type(name, clazz):
    txt = f"{name or ''} {clazz or ''}".lower()
    if "koridor" in txt or "hol" in txt or "corridor" in txt: return "corridor"
    if "merdiven" in txt or "stair" in txt: return "stair"
    if "banyo" in txt or "wc" in txt or "lavabo" in txt or "toilet" in txt: return "bathroom"
    if "mutfak" in txt or "kitchen" in txt: return "kitchen"
    if "balkon" in txt or "balcony" in txt: return "balcony"
    if "oda" in txt or "room" in txt: return "room"
    return "unknown"

def infer_level(name):
    if not name: return ""
    m = re.search(r"(zemin|b\d+|l\d+|\d+\.kat|kat\s*\d+)", name.lower())
    return m.group(0) if m else ""

# ---------------- Main (parametric) ----------------
def main():
    if len(sys.argv) < 3:
        print("Usage: python parse_gml_to_rooms_csv.py <input_gml> <output_csv>")
        sys.exit(1)
    in_gml = Path(sys.argv[1])
    out_csv = Path(sys.argv[2])
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    root = load_gml_safely(in_gml)
    id2poly = collect_polys(root)
    rooms = root.findall(".//bldg:Room", NS)

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["room_id","level","name","type","area_m2","height_m","volume_m3","floor_z","ceiling_z"])
        for r in rooms:
            rid   = r.get(f"{{{NS['gml']}}}id") or ""
            name  = t(r, "./gml:name")
            clazz = t(r, "./bldg:class")
            rtype = infer_type(name, clazz)
            level = infer_level(name)
            vol   = d_attr(r, "volume")
            h,fz,cz = extract_room_height_from_refs(r, id2poly)
            area   = extract_floor_area_from_refs(r, id2poly)
            w.writerow([
                rid, level or "", name or "", rtype,
                f"{area:.3f}" if isinstance(area,(int,float)) else "",
                f"{h:.3f}"    if isinstance(h,(int,float))    else "",
                f"{vol:.3f}"  if isinstance(vol,(int,float))  else "",
                f"{fz:.3f}"   if isinstance(fz,(int,float))   else "",
                f"{cz:.3f}"   if isinstance(cz,(int,float))   else "",
            ])
    print(f"Wrote: {out_csv}")

if __name__ == "__main__":
    main()