# BIM Analytics & Safety Rules

A Python pipeline for extracting room-level metrics from multi-source BIM data (CityGML and DXF), automatically classifying space types, and detecting safety hazards through rule-based analysis.

## 🎯 Overview

This project processes building information from **CityGML 3D models** and **DXF 2D architectural plans** to generate:
- **Room-level metrics** (area, height, volume, type classification)
- **Automated summaries** (counts and total areas by space type)
- **Safety hazard detection** (low ceilings, narrow corridors, small bathrooms/kitchens, unclassified rooms)
- **Comparative analysis** across multiple datasets

## 📊 Results Summary

- **237 rooms** analyzed across **4 datasets** (3 CityGML + 1 DXF)
- **Total area:** 1,689 m²
- **Type classification:** Reduced unknown rate from ~80% to 28% through intelligent filtering and abbreviation mapping
- **Key metrics:** Room (59), Livingroom (28), Corridor (32), Bathroom (26), Kitchen (12), Stairs (12), Elevator (9)

## 📥 Datasets

The input BIM datasets (CityGML and DXF files) are available for download:

**📁 [Download Datasets from Google Drive](https://drive.google.com/drive/folders/1HVgw0w9U7utlXjX8Sb5WaRm94A7aFFtP?usp=sharing)

**Dataset Contents:**
- `gml_site_A/building.gml` - CityGML 3D building model (Site A)
- `gml_site_B/building.gml` - CityGML 3D building model (Site B)
- `gml_site_C/building.gml` - CityGML 3D building model (Site C)
- `cad_block_D/plan.dxf` - DXF 2D architectural plan (Block D)

**Instructions:**
1. Download the datasets from the Google Drive link above
2. Extract the zip file
3. Place the `Datasets/` folder in the project root directory (same level as `Python_Scripts/`)
4. Run the pipeline: `python Python_Scripts/batch_run.py`

## 🚀 Quick Start

### Prerequisites
```bash
pip install lxml shapely numpy pandas matplotlib ezdxf
```

### Run Full Pipeline
```bash
python Python_Scripts/batch_run.py
```

This processes all datasets in `Datasets/` and generates:
- Per-dataset outputs in `Results/<dataset>/`
- Combined analysis in `Results/combined/`

### Process Single Dataset

**CityGML:**
```bash
python Python_Scripts/parse_gml_to_rooms_csv.py Datasets/gml_site_A/building.gml Results/gml_site_A/rooms.csv
python Python_Scripts/enrich_types.py Results/gml_site_A/rooms.csv Results/gml_site_A/rooms_enriched.csv
python Python_Scripts/summarize_any.py Results/gml_site_A/rooms_enriched.csv Results/gml_site_A/summary_gml_site_A.csv
python Python_Scripts/summary_viz.py Results/gml_site_A/rooms_enriched.csv Results/gml_site_A
```

**DXF:**
```bash
python Python_Scripts/dxf_to_rooms_csv.py Datasets/cad_block_D/plan.dxf Results/cad_block_D/rooms.csv --room-layer ROOMS --text-layer Standart --default-height 2.70 --level L2 --text-max-dist 8.0
python Python_Scripts/enrich_types.py Results/cad_block_D/rooms.csv Results/cad_block_D/rooms_enriched.csv
python Python_Scripts/summarize_any.py Results/cad_block_D/rooms_enriched.csv Results/cad_block_D/summary_cad_block_D.csv
python Python_Scripts/summary_viz.py Results/cad_block_D/rooms_enriched.csv Results/cad_block_D
```

## 📁 Project Structure

```
02_BIM_Analytics/
├── README.md                          # This file
├── Datasets/                          # Input BIM files
│   ├── gml_site_A/building.gml
│   ├── gml_site_B/building.gml
│   ├── gml_site_C/building.gml
│   └── cad_block_D/plan.dxf
├── Python_Scripts/                    # Core pipeline scripts
│   ├── batch_run.py                  # Orchestrates full pipeline
│   ├── parse_gml_to_rooms_csv.py     # CityGML parser
│   ├── dxf_to_rooms_csv.py           # DXF parser
│   ├── enrich_types.py               # Type inference & normalization
│   ├── summarize_any.py              # Aggregated statistics
│   ├── summary_viz.py                # Charts (bar plots, histograms)
│   ├── hazards.py                    # Safety rule engine
│   ├── combine_enriched.py          # Multi-dataset merge
│   └── inspect_dxf_layers.py         # DXF debug tool
├── Results/                           # Generated outputs
│   ├── gml_site_A/
│   │   ├── rooms.csv
│   │   ├── rooms_enriched.csv
│   │   ├── summary_gml_site_A.csv
│   │   ├── roomtype_distribution.png
│   │   └── area_hist.png
│   ├── gml_site_B/
│   ├── gml_site_C/
│   ├── cad_block_D/
│   └── combined/
│       ├── rooms_enriched_all.csv
│       ├── summary_rooms_enriched_all.csv
│       ├── roomtype_distribution.png
│       └── area_hist.png
└── Documentation/
    ├── README_Analytics.md            # Detailed methodology & results
    └── Project_Brief_BIM_Analytics.md # One-page project brief
```

## 🔧 Key Features

### Multi-Format Support
- **CityGML:** Extracts 3D room geometry, floor/ceiling surfaces, height/volume
- **DXF:** Converts 2D polygon boundaries (LWPOLYLINE/POLYLINE/HATCH) to room data

### Intelligent Type Classification
- **Name normalization:** Handles Turkish characters, mojibake, Unicode issues
- **Abbreviation mapping:** B.M → bathroom, Ç.M → laundry, KİLER → storage
- **Material filtering:** Removes noise (e.g., "Taban: seramik", "Duvar: plastik boya")
- **Keyword inference:** Turkish/English synonyms (salon → livingroom, koridor → corridor)

### Safety Hazard Detection
- Low ceiling (< 2.40 m)
- Small bathroom (< 3.0 m²)
- Small kitchen (< 7.0 m²)
- Narrow corridor (approx width < 1.10 m)
- Unclassified rooms (type == unknown)
- Name/type mismatches

### Visualization
- Room type distribution (bar charts)
- Area histograms
- Per-dataset and combined views

## 📈 Sample Output

### Type Distribution
![Combined Types](Results/combined/roomtype_distribution.png)

### Area Histogram
![Combined Areas](Results/combined/area_hist.png)

## 📚 Documentation

- **Full methodology:** See [Documentation/README_Analytics.md](Documentation/README_Analytics.md)
- **Project brief:** See [Documentation/Project_Brief_BIM_Analytics.md](Documentation/Project_Brief_BIM_Analytics.md)

## 🛠️ Technical Details

### Dependencies
- `lxml` — XML/GML parsing
- `ezdxf` — DXF file reading
- `shapely` — Geometric operations (polygons, areas)
- `pandas` — Data manipulation
- `matplotlib` — Visualization
- `numpy` — Numerical operations

### Data Schema

**Input:** CityGML `bldg:Room` elements or DXF polygons with TEXT/MTEXT labels

**Output (rooms.csv):**
- `room_id`, `level`, `name`, `type`, `area_m2`, `height_m`, `volume_m3`, `floor_z`, `ceiling_z`

**Enriched (rooms_enriched.csv):**
- Adds: `type_inferred`, `type_final`, `name_normalized`

## 🔬 Reproducibility

All scripts accept command-line arguments for input/output paths. See individual script `--help` for options.

**Update combined results only:**
```bash
python Python_Scripts/combine_enriched.py
python Python_Scripts/summarize_any.py Results/combined/rooms_enriched_all.csv Results/combined/summary_rooms_enriched_all.csv
python Python_Scripts/summary_viz.py Results/combined/rooms_enriched_all.csv Results/combined
```

## 🚧 Future Work

- Extend to Blender 3D models
- Multi-dataset hazard rule engine with dataset-specific thresholds
- Automated PDF report generation with embedded charts
- Integration with Digital Twin prototype (IoT sensor mapping to BIM spaces)

## 📄 License

This project is available for academic and research purposes. Please cite appropriately if used in research.

## 👤 Author

**Süleyman Sarılar**

- GitHub: [@suleymansarilar](https://github.com/suleymansarilar)
- Repository: [bim-analytics-safety-rules](https://github.com/suleymansarilar/bim-analytics-safety-rules)

