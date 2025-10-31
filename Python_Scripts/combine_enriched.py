# -*- coding: utf-8 -*-
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "Results"
COMBINED = RESULTS / "combined"
COMBINED.mkdir(parents=True, exist_ok=True)

out_file = COMBINED / "rooms_enriched_all.csv"
first = True
header = None

with open(out_file, "w", newline="", encoding="utf-8") as g:
    w = None
    for sub in RESULTS.iterdir():
        if not sub.is_dir() or sub.name == "combined":
            continue
        f = sub / "rooms_enriched.csv"
        if not f.exists():
            continue
        with open(f, encoding="utf-8") as h:
            r = csv.DictReader(h)
            if first:
                header = r.fieldnames
                w = csv.DictWriter(g, fieldnames=header)
                w.writeheader()
                first = False
            for row in r:
                w.writerow(row)

print(f"Wrote: {out_file}")
