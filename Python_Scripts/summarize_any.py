# -*- coding: utf-8 -*-
import csv
import sys
from pathlib import Path
from collections import defaultdict

# project root (02_BIM_Analytics/)
ROOT = Path(__file__).resolve().parents[1]

# input path (required)
INP = Path(sys.argv[1]) if len(sys.argv) > 1 else (ROOT / "Results" / "rooms_enriched.csv")

# output path (optional, if provided use it; otherwise default under Results/)
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else (ROOT / "Results" / ("summary_" + INP.stem + ".csv"))

by_type = defaultdict(lambda: {"count": 0, "area": 0.0})
by_level = defaultdict(lambda: {"count": 0, "area": 0.0})

with open(INP, encoding="utf-8") as f:
    r = csv.DictReader(f)
    # prefer enriched column if exists
    use_col = "type_final" if "type_final" in r.fieldnames else "type"
    for row in r:
        t = row.get(use_col) or "unknown"
        l = row.get("level") or "unknown"
        a = float(row["area_m2"]) if row.get("area_m2") else 0.0
        by_type[t]["count"] += 1
        by_type[t]["area"]  += a
        by_level[l]["count"] += 1
        by_level[l]["area"]  += a

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as g:
    w = csv.writer(g)
    w.writerow(["group", "key", "count", "total_area_m2"])
    for k, v in sorted(by_type.items()):
        w.writerow(["type", k, v["count"], f"{v['area']:.2f}"])
    for k, v in sorted(by_level.items()):
        w.writerow(["level", k, v["count"], f"{v['area']:.2f}"])

print(f"Wrote: {OUT}")