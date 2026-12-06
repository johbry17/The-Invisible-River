# The Invisible River
**DC's Hidden Hydrology: Watersheds, Stormwater, and the Urban Landscape**

> *How has urban development reshaped the natural drainage geography of Washington, DC,
> and how does the city manage the resulting relationship between water, infrastructure,
> and the urban landscape?*

## Project Status

**Phase 1 Complete:** Data acquisition, exploratory analysis, and feasibility investigation.

**Key findings:**
- Washington DC is **40.9% impervious surface** (72.52 km² of 177.46 km²)
- Three major drainage basins: Rock Creek, Anacostia River, Potomac direct drainage
- 188 TMDL subwatersheds characterised with individual imperviousness estimates
- 58,226 green infrastructure (BMP) installations documented
- DOEE integrated flood model covers significantly more area than FEMA regulatory mapping

## Repository Structure

```
data/
  raw/          — Original downloaded datasets (not committed; see catalog)
  processed/    — Cleaned, reprojected, validated GeoPackages
  exports/      — QGIS-ready and web-ready GeoPackages + summary tables
  metadata/     — Acquisition log and dataset catalog
notebooks/      — Jupyter notebooks (EDA, analysis documentation)
src/
  acquisition/  — Download scripts for DC GIS, USGS, and other sources
  inspection/   — Vector and raster inspection utilities
  processing/   — Spatial processing helpers (CRS, clipping, zonal stats)
  analysis/     — Thematic analysis modules
  export/       — Export pipeline and dataset catalog management
outputs/
  maps/         — Preliminary analytical maps
  tables/       — Summary statistics tables
docs/           — Project documentation, QGIS guide, launch report
qgis/           — QGIS project file (future)
```

## Setup

```bash
# Option 1: Conda environment
conda env create -f environment.yml
conda activate invisible-river

# Option 2: pip
pip install -r requirements.txt
```

The project uses Python 3.10 in the `dev` conda environment.

## Reproducing the Analysis

```bash
# 1. Acquire all DC GIS datasets
python -m src.acquisition.dc_gis_layers
python -m src.acquisition.remaining_layers

# 2. Run all analysis modules
python run_analysis.py

# 3. Build export packages
python -m src.export.prepare_exports
```

Download the USGS StreamStats rasters manually (see `docs/PROJECT_LAUNCH_REPORT.md`):
- Flow accumulation (Cat.tif, 34 MB compressed): DOI 10.5066/P9AJLI3I
- Flow direction (Fdr.tif, 408 MB compressed): DOI 10.5066/P9AJLI3I
- 1-m LiDAR DEM (demaoi.tif, 1.52 GB compressed): DOI 10.5066/P9AJLI3I

## Data Sources

| Theme | Source | Key layers |
|---|---|---|
| Watersheds | DOEE / DC GIS | DC Watersheds, Subwatersheds |
| Hydrography | DC GIS / USGS NHDPlus HR | Streams, Waterbodies, NHD Flowlines |
| Impervious Surfaces | DOEE / DC GIS | 2021, 2023, 2025 editions |
| Stormwater Infrastructure | DOEE / DC GIS | CSS/MS4 areas, outfalls, storm drains, BMPs |
| Flood Hazard | DC GIS / FEMA / DOEE | FEMA NFHL, DOEE Integrated Flood Model |
| Tree Canopy | DC GIS | By ward and ANC, 2015 & 2020 |
| Terrain | USGS StreamStats | 1-m flow direction and accumulation |
| HUC Boundaries | USGS WBD | HUC-8, HUC-10 |

See `docs/PROJECT_LAUNCH_REPORT.md` for the complete dataset inventory and analysis findings.

## Documents

- [`docs/PROJECT_LAUNCH_REPORT.md`](docs/PROJECT_LAUNCH_REPORT.md) — Full project launch report
- [`docs/QGIS_LEARNING_EXERCISE.md`](docs/QGIS_LEARNING_EXERCISE.md) — Hands-on QGIS exercises
- [`docs/dataset_catalog.md`](docs/dataset_catalog.md) — Dataset inventory

## License

Original written content, documentation, and visualizations are licensed under [CC BY 4.0](LICENSE.md).
Source code is licensed separately under the [MIT License](LICENSE-CODE.md).
Third-party data and materials are subject to their respective licenses and terms of use.

## Author

Bryan Johns, 2027  
[bryan.johns@informedwanderer.com](mailto:bryan.johns@informedwanderer.com) | [LinkedIn](https://www.linkedin.com/in/b-johns/) | [GitHub](https://github.com/johbry17) | [Portfolio](https://informedwanderer.com)  
— Fluent in Data. Fluent in Human.


