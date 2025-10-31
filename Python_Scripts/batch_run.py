# -*- coding: utf-8 -*-
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "Datasets"
RESULTS  = ROOT / "Results"
SCRIPTS  = ROOT / "Python_Scripts"
PY       = sys.executable  # current python

def run(cmd):
    print(">", " ".join(map(str, cmd)))
    subprocess.run(cmd, check=True)

def process_gml(dataset_dir: Path):
    name   = dataset_dir.name
    gml    = dataset_dir / "building.gml"
    outdir = RESULTS / name
    outdir.mkdir(parents=True, exist_ok=True)

    rooms_csv = outdir / "rooms.csv"
    enr_csv   = outdir / "rooms_enriched.csv"
    sum_csv   = outdir / f"summary_{name}.csv"

    # 1) parse gml -> rooms.csv
    run([PY, SCRIPTS / "parse_gml_to_rooms_csv.py", str(gml), str(rooms_csv)])
    # 2) enrich -> rooms_enriched.csv
    run([PY, SCRIPTS / "enrich_types.py", str(rooms_csv), str(enr_csv)])
    # 3) summarize -> dataset-specific path (2. arg with target)
    run([PY, SCRIPTS / "summarize_any.py", str(enr_csv), str(sum_csv)])
    # 4) charts to dataset folder
    run([PY, SCRIPTS / "summary_viz.py", str(enr_csv), str(outdir)])

def main():
    # per-dataset
    for ds in DATASETS.iterdir():
        if not ds.is_dir():
            continue
        if (ds / "building.gml").exists():
            process_gml(ds)
        elif (ds / "plan.dxf").exists():
            print(f"[todo] CAD processing for {ds.name} (to be implemented).")
        else:
            print(f"Skip {ds.name}: no recognized input (need building.gml or plan.dxf).")

    # combined
    combdir = RESULTS / "combined"
    combdir.mkdir(parents=True, exist_ok=True)

    # merge all rooms_enriched.csv
    run([PY, SCRIPTS / "combine_enriched.py"])

    # summarize combined (2. arg: explicit output)
    run([
        PY, SCRIPTS / "summarize_any.py",
        str(combdir / "rooms_enriched_all.csv"),
        str(combdir / "summary_rooms_enriched_all.csv")
    ])

    # charts for combined
    run([
        PY, SCRIPTS / "summary_viz.py",
        str(combdir / "rooms_enriched_all.csv"),
        str(combdir)
    ])

if __name__ == "__main__":
    main()