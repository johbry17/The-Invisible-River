# The Invisible River
**DC's Hidden Hydrology: Watersheds, Stormwater, and the Urban Landscape**

> *How has urban development reshaped the natural drainage geography of Washington, DC,
> and how does the city manage the resulting relationship between water, infrastructure,
> and the urban landscape?*

## Project Status

**Phase 1.5 Complete:** Data foundation audited, corrected, and extended.

**Key verified findings:**
- Washington DC is **40.9% impervious surface** (72.52 km² of 177.46 km² total jurisdiction)
- Anacostia watershed is most impervious (45.7%); Potomac direct drainage is least (36.6%)
- FEMA Special Flood Hazard Area: **30.79 km²**; DOEE integrated 100-yr model: **51.16 km²**
- 58,226 BMP records (majority trees and rain barrels)
- 7 HUC-12 watershed units contain DC territory (all extend into MD/VA)

**Phase 1 errors corrected:** Pre-clip area bug in flood and impervious analyses;
FEMA area misreported (file size in MB confused with area in km²); flow direction
encoding; subwatershed percentages exceeding 100%. See `docs/PHASE_1_AUDIT.md`.

## Repository Structure

```
data/
  raw/          — Original downloaded datasets (not committed; see catalog)
  interim/      — Analytical intermediates (hillshade, etc.)
  processed/    — Cleaned, reprojected, validated GeoPackages
  exports/      — QGIS-ready GeoPackages + summary tables
  metadata/     — Acquisition log (48 entries) and dataset catalog
notebooks/      — Jupyter notebooks (EDA, analysis documentation)
src/
  acquisition/  — DC GIS + USGS download scripts; HUC-12 processing
  inspection/   — Vector and raster inspection utilities
  processing/   — Spatial processing helpers (CRS, clip, zonal stats)
  analysis/     — Watershed, impervious, flood, infrastructure, DEM analysis modules
  export/       — Export pipeline and catalog management
outputs/
  maps/         — Preliminary analytical maps
  tables/       — Summary statistics tables
docs/           — Project documentation
  PROJECT_LAUNCH_REPORT.md    — Current project status and verified findings
  PHASE_1_AUDIT.md            — Independent audit of Phase 1 errors and corrections
  dataset_catalog.md          — Full catalog of 48 datasets
  HISTORICAL_HYDROLOGY_RESEARCH.md — Historical source investigation
  QGIS_LEARNING_EXERCISE.md   — 10-exercise QGIS guide
qgis/           — QGIS project (future)
```

## Setup

```bash
# Option 1: Conda environment
conda env create -f environment.yml
conda activate invisible-river

# Option 2: pip into existing environment
pip install -r requirements.txt
```

The project uses Python 3.10. The active environment is `dev` in the local Anaconda installation.

## Reproducing the Analysis

```bash
# 1. Acquire DC GIS vector layers
python -m src.acquisition.dc_gis_layers
python -m src.acquisition.remaining_layers

# 2. Process HUC-12 from the downloaded WBD GeoPackage
python -m src.acquisition.process_huc12

# 3. Run all analysis modules
python run_analysis.py

# 4. Run DEM analysis (requires demaoi.tif; see manual downloads below)
python -m src.analysis.dem_analysis

# 5. Build export packages
python -m src.export.prepare_exports

# 6. Regenerate the dataset catalog
python generate_catalog.py
```

### Manual Downloads Required

Two large files must be downloaded manually before some analyses run:

| File | Size | URL | Local path |
|---|---|---|---|
| demaoi.tif (LiDAR DEM) | 7.28 GB | DOI [10.5066/P9AJLI3I](https://doi.org/10.5066/P9AJLI3I) | `data/raw/elevation/dem_tif/` |
| WBD_02_HU2_GPKG.zip | 430 MB | [USGS TNM S3](https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/WBD/HU2/GPKG/WBD_02_HU2_GPKG.zip) | `data/raw/hydrology/WBD_02_HU2_GPKG/` |

Both are present in the current working copy.

## Data Sources

| Theme | Source | Key layers |
|---|---|---|
| Watersheds | DOEE / DC GIS | DC Watersheds, Subwatersheds (188 TMDL units) |
| Hydrography | DC GIS / USGS NHDPlus HR | Streams, Waterbodies, NHD Flowlines |
| HUC Boundaries | USGS WBD (Region 02) | HUC-8, HUC-10, HUC-12 (7 DC units) |
| Impervious Surfaces | DOEE / DC GIS | 2021, 2023, 2025 editions (249K–250K features) |
| Stormwater Infrastructure | DOEE / DC GIS | CSS/MS4 areas, outfalls, storm drains, 58K BMPs |
| Flood Hazard | DC GIS / FEMA / DOEE | FEMA NFHL + SFHA-filtered; DOEE integrated model |
| Tree Canopy | DC GIS | By ward and ANC, 2015 & 2020 |
| Terrain | USGS StreamStats (DOI: 10.5066/P9AJLI3I) | 1-m LiDAR DEM, flow direction, flow accumulation |
| Soil | DC GIS | Soil type by hydrologic group |

## Documents

| Document | Location |
|---|---|
| Project status report | [`docs/PROJECT_LAUNCH_REPORT.md`](docs/PROJECT_LAUNCH_REPORT.md) |
| Phase 1 audit | [`docs/PHASE_1_AUDIT.md`](docs/PHASE_1_AUDIT.md) |
| Dataset catalog | [`docs/dataset_catalog.md`](docs/dataset_catalog.md) |
| Historical hydrology research | [`docs/HISTORICAL_HYDROLOGY_RESEARCH.md`](docs/HISTORICAL_HYDROLOGY_RESEARCH.md) |
| QGIS learning exercise | [`docs/QGIS_LEARNING_EXERCISE.md`](docs/QGIS_LEARNING_EXERCISE.md) |

## Important Notes

- **Do not use pre-existing area attribute columns after `gpd.clip()`** — always recalculate via `geometry.area` on the clipped GeoDataFrame.
- **The FEMA floodplain layer covers all of DC** including Zone X (minimal hazard). Filter to `FLD_ZONE in ('A', 'AE')` for the Special Flood Hazard Area.
- **Raw data files are excluded from Git** due to size (see `.gitignore`). Re-run the acquisition scripts to reproduce them.
- **Do not connect to the PostgreSQL database** for this pipeline; it is not part of the current workflow.

## License

Original written content, documentation, and visualisations: [CC BY 4.0](LICENSE.md).  
Source code: [MIT License](LICENSE-CODE.md).  
Third-party data subject to respective source licences.

## Author

Bryan Johns, 2027  
[bryan.johns@informedwanderer.com](mailto:bryan.johns@informedwanderer.com) | [LinkedIn](https://www.linkedin.com/in/b-johns/) | [GitHub](https://github.com/johbry17) | [Portfolio](https://informedwanderer.com)

