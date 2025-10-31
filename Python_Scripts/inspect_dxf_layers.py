# -*- coding: utf-8 -*-
import sys
from pathlib import Path
from collections import Counter
import ezdxf

if len(sys.argv) < 2:
    print("Usage: python inspect_dxf_layers.py <input_dxf>")
    sys.exit(1)

dxf_path = Path(sys.argv[1])
doc = ezdxf.readfile(str(dxf_path))
msp = doc.modelspace()

lw = Counter(e.dxf.layer for e in msp.query("LWPOLYLINE"))
pl = Counter(e.dxf.layer for e in msp.query("POLYLINE"))
ha = Counter(e.dxf.layer for e in msp.query("HATCH"))
tx = Counter(e.dxf.layer for e in msp.query("TEXT"))
mx = Counter(e.dxf.layer for e in msp.query("MTEXT"))
ins = Counter(e.dxf.layer for e in msp.query("INSERT"))

def show(title, c):
    print(f"\n{title}:")
    if not c:
        print("  (none)")
        return
    for k, v in c.most_common():
        print(f"  {k}: {v}")

show("LWPOLYLINE layers & counts", lw)
show("POLYLINE layers & counts", pl)
show("HATCH layers & counts", ha)
show("TEXT layers & counts", tx)
show("MTEXT layers & counts", mx)
show("INSERT layers & counts", ins)