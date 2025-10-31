# BIM Analytics – Multi‑Dataset Room Insights

This project extracts room‑level information from multiple CityGML and DXF datasets, enriches space types from names, and produces summaries, hazard checks, and visuals. The pipeline is reproducible and runs for all datasets with one command.

## Datasets
- **gml_site_A/building.gml** (CityGML)
- **gml_site_B/building.gml** (CityGML)
- **gml_site_C/building.gml** (CityGML)
- **cad_block_D/plan.dxf** (DXF/CAD)

All dataset outputs are written to `Results/<dataset>/`, and combined reports to `Results/combined/`.

## Method (Pipeline)

### For CityGML (GML) datasets:
1. Parse CityGML → `rooms.csv`
2. Enrich types/names → `rooms_enriched.csv`
3. Summarize counts and areas → `summary_*.csv`
4. Visualize → `roomtype_distribution.png`, `area_hist.png`

### For DXF/CAD datasets:
1. Parse DXF (LWPOLYLINE/POLYLINE/HATCH) + TEXT/MTEXT → `rooms.csv`
   - Filters out material notes (e.g., "Taban: seramik", "Duvar: plastik boya") and area-only labels
   - Associates room names with polygon centroids within configurable radius
2. Enrich types/names → `rooms_enriched.csv`
   - Handles Turkish abbreviations (B.M → bathroom, Ç.M → laundry, KİLER → storage)
   - Filters material notes and technical labels
3. Summarize and visualize (same as GML)

### Combined:
5. Merge across all datasets → `rooms_enriched_all.csv` + combined summary and charts

**Run the full batch:**
```bash
python Python_Scripts/batch_run.py
```

**Or process a single dataset manually:**
```bash
# For GML:
python Python_Scripts/parse_gml_to_rooms_csv.py Datasets/gml_site_A/building.gml Results/gml_site_A/rooms.csv
python Python_Scripts/enrich_types.py Results/gml_site_A/rooms.csv Results/gml_site_A/rooms_enriched.csv
python Python_Scripts/summarize_any.py Results/gml_site_A/rooms_enriched.csv Results/gml_site_A/summary_gml_site_A.csv
python Python_Scripts/summary_viz.py Results/gml_site_A/rooms_enriched.csv Results/gml_site_A

# For DXF:
python Python_Scripts/dxf_to_rooms_csv.py Datasets/cad_block_D/plan.dxf Results/cad_block_D/rooms.csv --room-layer ROOMS --text-layer Standart --default-height 2.70 --level L2 --text-max-dist 8.0
python Python_Scripts/enrich_types.py Results/cad_block_D/rooms.csv Results/cad_block_D/rooms_enriched.csv
python Python_Scripts/summarize_any.py Results/cad_block_D/rooms_enriched.csv Results/cad_block_D/summary_cad_block_D.csv
python Python_Scripts/summary_viz.py Results/cad_block_D/rooms_enriched.csv Results/cad_block_D
```

---

## Per‑Dataset Snapshots

For each dataset:
- **Summary CSV** is the numeric overview (by type/level → count and total area).
- **Type Distribution** shows how many rooms exist per space type.
- **Area Histogram** shows the distribution of room sizes.

### gml_site_A
- Summary CSV: `Results/gml_site_A/summary_gml_site_A.csv`
- Type Distribution:
  ![Types A](../Results/gml_site_A/roomtype_distribution.png)
- Area Histogram:
  ![Areas A](../Results/gml_site_A/area_hist.png)
- How to read:
  - In the CSV, check the "type" rows (e.g., livingroom, corridor) for "count" and "total_area_m2".
  - In the bar chart, the longest bar is the most frequent type.
  - In the histogram, peaks around 5–15 m² indicate typical room sizes.

### gml_site_B
- Summary CSV: `Results/gml_site_B/summary_gml_site_B.csv`
- Type Distribution:
  ![Types B](../Results/gml_site_B/roomtype_distribution.png)
- Area Histogram:
  ![Areas B](../Results/gml_site_B/area_hist.png)
- How to read:
  - Compare with A: Is corridor proportion higher in B?
  - Watch the right tail of the histogram (larger rooms) — are they more prominent than in A?

### gml_site_C
- Summary CSV: `Results/gml_site_C/summary_gml_site_C.csv`
- Type Distribution:
  ![Types C](../Results/gml_site_C/roomtype_distribution.png)
- Area Histogram:
  ![Areas C](../Results/gml_site_C/area_hist.png)
- How to read:
  - Is the balance between livingroom and corridor similar to A/B?
  - Is the area distribution wider/narrower? Where do the main peaks occur?

### cad_block_D (DXF)
- **Source:** 2D CAD plan (`plan.dxf`) with closed LWPOLYLINE boundaries on layer "ROOMS" and room names on layer "Standart"
- **Processing:** DXF parser extracts polygons, filters material notes (e.g., "Taban: seramik", "Duvar: plastik boya"), associates names via centroid matching
- **Type enrichment:** Turkish abbreviations and synonyms handled (B.M → bathroom, Ç.M → laundry, KİLER → storage, VESTİYER → corridor)
- Summary CSV: `Results/cad_block_D/summary_cad_block_D.csv`
- Type Distribution:
  ![Types D](../Results/cad_block_D/roomtype_distribution.png)
- Area Histogram:
  ![Areas D](../Results/cad_block_D/area_hist.png)
- How to read:
  - DXF data typically has fewer 3D attributes (no height/volume from geometry); default height applied (2.70 m in this case)
  - Compare type distribution with GML datasets: Are livingroom/corridor ratios similar?
  - Area histogram may reflect CAD drawing precision and polygon closure method

Tips:
- Open CSVs in Excel to filter by type (e.g., kitchen/bathroom).
- In the type chart, note any dataset‑specific differences (e.g., "B has a higher corridor ratio" or "D has more storage spaces").
- From the histogram, summarize typical ranges (e.g., "Most rooms in A and C cluster in 5–15 m²; D shows a wider spread").

---

## Combined Insights

This section merges results from **all datasets** (both GML and DXF sources):
- **CityGML datasets:** `gml_site_A`, `gml_site_B`, `gml_site_C`
- **DXF dataset:** `cad_block_D`

- Summary CSV: `Results/combined/summary_rooms_enriched_all.csv`
- Charts:
  - ![Combined Types](../Results/combined/roomtype_distribution.png)
  - ![Combined Areas](../Results/combined/area_hist.png)

**Key observations (latest analysis):**
- **Data sources:** Combined from 3 CityGML files (gml_site_A, gml_site_B, gml_site_C) + 1 DXF file (cad_block_D)
- **Total rooms:** 237 (170 from GML datasets + 67 from DXF dataset)
- **Total area:** 1,689 m² (combined from all sources)
- **Type breakdown:**
  - Room: 59 adet (488 m²) — largest by area
  - Livingroom: 28 adet (429 m²) — second largest
  - Corridor: 32 adet (222 m²)
  - Bathroom: 26 adet (125 m²)
  - Kitchen: 12 adet (146 m²)
  - Stairs: 12 adet (145 m²)
  - Elevator: 9 adet (44 m²)
  - Unknown: 67 adet (90 m²) — 28% of total, down from initial ~80% after DXF material filtering and abbreviation mapping
- **Dominant types by count:** Room (59), Unknown (67), Corridor (32)
- **Dominant types by area:** Room (488 m²), Livingroom (429 m²), Corridor (222 m²)
- **Unknown reduction:** Material note filtering (Taban/Tavan/Duvar) and Turkish abbreviation mapping (B.M, Ç.M, KİLER, etc.) reduced unknown rate significantly
- **Room size distribution:** Most rooms fall within ~5–15 m²; larger living spaces and common areas create right tail in histogram
- **Data source differences:**
  - **CityGML (gml_site_A, B, C):** Provides 3D geometry → room height and volume extracted from FloorSurface/CeilingSurface Z-coordinates
  - **DXF (cad_block_D):** 2D plan → uses default height (2.70 m) for all rooms; area calculated from polygon boundaries

To refresh the numbers above, open:
`Results/combined/summary_rooms_enriched_all.csv`
and recalculate if datasets change.

---

## Automated Hazard Rules (current)
- **Low ceiling:** height_m < 2.40 m
- **Extra tall ceiling:** height_m > 4.00 m (optional)
- **Small bathroom:** area_m2 < 3.0 m²
- **Small kitchen:** area_m2 < 7.0 m²
- **Narrow corridor (approx):** sqrt(area_m2) < 1.10 m (width proxy)
- **Unclassified room:** type == unknown
- **Suspicious name:** name contains unusual characters or patterns
- **Name/type mismatch:** e.g., name contains "asansor/elevator" but type != elevator

Findings (single dataset run) are written to `Results/<dataset>/hazards.csv`. The rule engine can be extended to multi‑dataset mode and DXF‑specific checks.

---

## Reproducibility

**Scripts:**
- Batch runner: `Python_Scripts/batch_run.py`
- GML parsing: `parse_gml_to_rooms_csv.py`
- DXF parsing: `dxf_to_rooms_csv.py`
- Enrichment: `enrich_types.py`
- Summaries: `summarize_any.py` (supports explicit output path as the 2nd argument)
- Visuals: `summary_viz.py`
- Merge: `combine_enriched.py`
- Layer inspector: `inspect_dxf_layers.py` (debug DXF layer names)

**Update "combined" only:**
```bash
python Python_Scripts/combine_enriched.py
python Python_Scripts/summarize_any.py Results/combined/rooms_enriched_all.csv Results/combined/summary_rooms_enriched_all.csv
python Python_Scripts/summary_viz.py   Results/combined/rooms_enriched_all.csv Results/combined
```

**DXF preparation (CAD workflow):**
1. Draw closed LWPOLYLINE boundaries for each room on a dedicated layer (e.g., "ROOMS")
2. Place room names (TEXT/MTEXT) on another layer (e.g., "Standart")
3. Avoid mixing material notes (e.g., "Taban: seramik") in the same layer as room names
4. Export to DXF (AutoCAD 2013 ASCII recommended)
5. Run `inspect_dxf_layers.py` to verify layer names before parsing

---

## Next Steps
- Extend hazards to combined mode and dataset‑specific thresholds
- Add support for Blender 3D models (if available)
- Export this README to PDF (e.g., with Pandoc) with charts embedded
- Add automated report generation (HTML/PDF) from combined summaries
