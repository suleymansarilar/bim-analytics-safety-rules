# -*- coding: utf-8 -*-
import sys
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def main():
    if len(sys.argv) < 3:
        print("Usage: python summary_viz.py <input_rooms_enriched.csv> <output_dir>")
        sys.exit(1)
    INP = Path(sys.argv[1])
    OUTDIR = Path(sys.argv[2])
    OUTDIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INP, encoding="utf-8")
    type_col = "type_final" if "type_final" in df.columns else "type"

    ax = df[type_col].value_counts().plot(kind="barh", color="skyblue", title="Room Type Distribution")
    ax.set_xlabel("Count"); ax.set_ylabel(type_col)
    plt.tight_layout(); plt.savefig(OUTDIR / "roomtype_distribution.png", dpi=150); plt.close()

    ax = df["area_m2"].astype(float).plot.hist(bins=12, color="gold", title="Room Area Histogram")
    ax.set_xlabel("Area [m^2]")
    plt.tight_layout(); plt.savefig(OUTDIR / "area_hist.png", dpi=150); plt.close()

    print(f"Saved charts to {OUTDIR}")

if __name__ == "__main__":
    main()