import csv
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
IN  = ROOT / "Results" / "rooms.csv"
OUT = ROOT / "Results" / "summary.csv"

by_type = defaultdict(lambda: {"count":0, "area":0.0})
by_level = defaultdict(lambda: {"count":0, "area":0.0})

with open(IN, encoding="utf-8") as f:
    r = csv.DictReader(f)
    for row in r:
        typ = row["type"] or "unknown"
        lvl = row["level"] or "unknown"
        area = float(row["area_m2"]) if row["area_m2"] else 0.0
        by_type[typ]["count"] += 1
        by_type[typ]["area"]  += area
        by_level[lvl]["count"] += 1
        by_level[lvl]["area"]  += area

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["group","key","count","total_area_m2"])
    for k,v in sorted(by_type.items()):
        w.writerow(["type", k, v["count"], f"{v['area']:.2f}"])
    for k,v in sorted(by_level.items()):
        w.writerow(["level", k, v["count"], f"{v['area']:.2f}"])

print(f"Wrote: {OUT}")
