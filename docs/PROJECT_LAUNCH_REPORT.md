# The Invisible River: DC's Hidden Hydrology
## Project Status Report — Phase 1.5 (Foundation Audit and Integration)

**Author:** Bryan Johns  
**Date:** December 2026  
**Repository:** johbry17/The-Invisible-River  
**Phase:** 1.5 — Foundation audit, corrections, and integration of manual downloads

> **This report reflects the state of the project after Phase 1.5 audit and corrections.
> Phase 1 findings that were incorrect have been corrected here. See
> `docs/PHASE_1_AUDIT.md` for a full account of what was wrong, what was changed,
> and how corrections were validated.**

---

## Executive Summary

The Invisible River is a geospatial research and data visualisation project
investigating how urban development has reshaped the natural drainage geography
of Washington, DC. This report documents the completion of the data foundation
phase, including an independent audit of Phase 1 outputs that identified and
corrected several significant errors.

**Verified findings:**
- Washington DC has **72.52 km² of impervious surface** (40.9% of its 177.46 km² total area, including water surfaces)
- Anacostia River watershed is the most impervious at **45.7%**; Potomac direct drainage is least at **36.6%**
- FEMA Special Flood Hazard Area (Zone A/AE): **30.79 km²**
- DOEE Integrated Flood Model 100-year scenario: **51.16 km²** (66% more than FEMA SFHA)
- DOEE BMP inventory: **58,226 records**, majority of which are trees and rain barrels
- 7 HUC-12 watershed units contain DC territory (not 6 as previously stated)

**Corrected from Phase 1:**
- Phase 1 erroneously reported FEMA floodplain area as "~7.3 km²" (was file size in MB, not area in km²)
- Phase 1 erroneously reported DOEE 100-year flood model as "~102 km²" (pre-clip area bug; correct: 51.16 km²)
- Subwatershed impervious values reported up to 3,337% (pre-clip area bug; correct range: 2.5–99.9%)
- Major watershed imperviousness off by 1–2 ppts (same bug; now corrected)
- Flow direction raster values reported as 1–12 (bilinear resampling artefact; correct: 1,2,4,8,16,32,64,128)

---

## 1. Dataset Inventory

See `docs/dataset_catalog.md` for the full catalog with status, format, CRS,
and known limitations for all 48 logged datasets.

### 1.1 Summary by Theme

| Theme | Datasets | Key layers |
|---|---|---|
| Boundaries | 3 | DC boundary, quadrants, neighbourhood clusters |
| Watersheds & Hydrology | 15 | DC watersheds, subwatersheds, HUC-8/10/12, streams, NHD flowlines, wetlands, soils |
| Impervious Surfaces | 3 | 2021, 2023, 2025 editions (249K–250K features each) |
| Stormwater & Sewer | 7 | CSS/MS4 areas & sewersheds, outfalls, storm drains, BMPs |
| Flood Hazard | 7 | FEMA NFHL 2016/2020/2023, DOEE integrated model 1yr/100yr, tidal, storm surge |
| Tree Canopy | 5 | By ward and ANC, 2015 and 2020 |
| Terrain & Elevation | 4 | 1-m LiDAR DEM (7.3 GB), flow accumulation (117 MB), flow direction (361 MB), hillshade |

### 1.2 Notable Gaps

| Dataset | Status | Path forward |
|---|---|---|
| Stormwater pipe network | Restricted | Cannot be acquired; noted in USGS documentation |
| Historical buried waterway GIS | Not found | Research strategy in `docs/HISTORICAL_HYDROLOGY_RESEARCH.md` |
| NLCD / CBP 1-m land cover | Not acquired | Acquire in Phase 2 for complete land cover breakdown |
| CSO overflow records | Not acquired | EPA ECHO has partial data; structured records need FOIA |

---

## 2. Verified Analytical Findings

All findings below were independently recalculated from raw source data.
See `docs/PHASE_1_AUDIT.md` for methodology.

### 2.1 Impervious Surface (2025)

| Metric | Value | Denominator |
|---|---|---|
| DC total impervious | 72.52 km² | — |
| DC impervious % | **40.9%** | 177.46 km² (total jurisdiction incl. water) |
| Anacostia watershed | 33.98 km² / **45.7%** | 74.35 km² |
| Rock Creek watershed | 15.22 km² / **38.6%** | 39.41 km² |
| Potomac direct drainage | 23.29 km² / **36.6%** | 63.70 km² |

**Denominator note:** 177.46 km² includes water surfaces within DC's jurisdiction
(Potomac and Anacostia rivers). Using a land-only denominator would increase
the percentage to approximately 45–47%; an exact figure requires a water-mask layer
not currently in the project.

**Subwatershed range:** 2.5%–99.9% across 188 TMDL subwatersheds, median 42.5%.

### 2.2 Flood Hazard

| Layer | Total area (km²) | Method |
|---|---|---|
| FEMA NFHL 2023 — all zones | 177.44 | Covers entire DC including Zone X (minimal hazard) |
| FEMA NFHL 2023 — SFHA only (Zone A/AE) | **30.79** | 1% annual chance flood zones |
| FEMA NFHL 2023 — Zone X (500-year) | 3.92 | 0.2% annual chance |
| FEMA NFHL 2023 — Zone X (minimal) | 142.02 | Low/no hazard |
| DOEE Integrated Model 100-year | **51.16** | Full layer area, geometry.area |
| DOEE Integrated Model 1-year | **21.04** | Full layer area, geometry.area |
| Tidal Shoreline Flood Hazard | 22.67 | Potomac/Anacostia tidal |
| Hurricane Storm Surge | 16.21 | Storm surge scenarios |

**Important distinction:** The FEMA layer stores all zones including Zone X
(minimal hazard covering 142 km²). Any comparison with the DOEE model must
use only the SFHA-filtered layer. The exported `flood_hazard.gpkg` now includes
both complete and SFHA-filtered FEMA layers.

**On DOEE vs FEMA:** The DOEE 100-year model (51.16 km²) covers 66% more area
than the FEMA SFHA (30.79 km²). The composition of this difference — riverine,
pluvial, and tidal components — is not fully documented in the available layer
attributes. The DOEE model's `DEPTH` field (0.5–3.0 ft or m — unit requires
confirmation from DOEE) provides flood depth information.

### 2.3 Green Infrastructure (BMP Inventory)

**Total records: 58,226** (58,224 unique IDs; 2 duplicates — negligible)

| BMP Type | Records | % |
|---|---|---|
| Shade Tree | 14,559 | 25.0% |
| Tree planting | 9,200 | 15.8% |
| Rain Barrel | 7,784 | 13.4% |
| Bayscaping | 4,405 | 7.6% |
| Intensive green roof | 2,350 | 4.0% |
| Traditional bioretention | 2,102 | 3.6% |
| Extensive green roof | 1,880 | 3.2% |
| Other types | 15,946 | 27.4% |

**Note:** ~61% of records are trees, rain barrels, or landscaping interventions.
These are legitimate BMPs but should be distinguished from capital engineering
BMPs (bioretention, permeable pavement, cisterns) in any performance analysis.

### 2.4 Watershed Boundaries

| System | Units | Coverage | Appropriate use |
|---|---|---|---|
| DOEE DC Watersheds | 3 | DC only (clipped) | DC-specific major basin analysis |
| DOEE Subwatersheds (TMDL) | 188 | DC only | DC drainage management; primary analytical unit |
| USGS WBD HUC-10 | 6 | Regional (DC + MD + VA) | Regional drainage context |
| USGS WBD HUC-12 | 7 (primary DC) + 6 (context) | Regional | USGS StreamStats watershed context |

**Key fact:** No HUC boundary unit is entirely within DC. All 7 primary HUC-12
units extend into MD and/or VA. The DOEE subwatersheds are the most analytically
appropriate unit for DC-specific work.

### 2.5 Terrain Products

All three USGS StreamStats rasters (DEM, flow direction, flow accumulation)
are **co-registered**: identical extent, 1-m resolution, EPSG:26985.

| Raster | File | Dimensions | Key stats |
|---|---|---|---|
| LiDAR DEM | demaoi.tif (7.28 GB) | 44,419 × 40,709 | Elevation −2.87 to 172.59 m; 41.4% valid |
| Flow Accumulation | Cat.tif (117 MB) | 44,419 × 40,709 | D8 method; pipe-network conditioned |
| Flow Direction | Fdr.tif (361 MB) | 44,419 × 40,709 | D8 encoding: 1,2,4,8,16,32,64,128 |

---

## 3. Data Compatibility Assessment

### 3.1 Easily integrated

- DC Boundary + Watersheds + Subwatersheds: same source, clean geometries
- Impervious 2025 + Watersheds: spatial intersection works (confirmed)
- Stormwater layers: consistent spatial coverage, clean
- FEMA + DOEE flood layers: spatially compatible; zone semantics differ

### 3.2 Requires care

| Combination | Issue |
|---|---|
| Impervious polygons + clip operations | Very large dataset; always use `geometry.area` after clipping, never pre-existing area attribute |
| FEMA flood layer | Must filter by FLD_ZONE (A, AE) to get SFHA; full layer includes non-hazard Zone X |
| DOEE flood model geometries | 1,946–3,839 invalid geometries repaired per analysis run; source data quality limitation |
| Impervious 2021 vs 2023 vs 2025 | Minor mapping updates vs land-cover change unknown; don't assume 1:1 comparability |

---

## 4. QGIS Readiness

QGIS 3.44 is installed. Three export GeoPackages are ready:

| File | Layers | Notes |
|---|---|---|
| `invisible_river_basemaps.gpkg` | DC boundary, watersheds (3 levels), HUC-8/10/12, streams, waterbodies, NHD | Ready for QGIS |
| `invisible_river_stormwater.gpkg` | CSS/MS4 areas, sewersheds, outfalls, storm drains, BMPs | Ready for QGIS |
| `invisible_river_flood.gpkg` | FEMA all zones + SFHA filtered (2016/2023), DOEE 1yr/100yr, tidal, surge | SFHA-filtered layers now included |

Additional QGIS-ready files in `data/raw/elevation/`:
- `cat_tif/Cat.tif` — 1-m flow accumulation raster
- `fdr_tif/Fdr.tif` — 1-m flow direction raster
- `dem_tif/demaoi.tif` — 1-m LiDAR DEM (7.28 GB; large but loadable in QGIS)

The QGIS learning exercise is at `docs/QGIS_LEARNING_EXERCISE.md`.

---

## 5. Notebooks

| Notebook | Content | Status |
|---|---|---|
| `01_environment_and_data_inventory.ipynb` | Environment, package versions, data catalog | Exists |
| `02_watersheds_and_hydrology.ipynb` | Watershed inspection, hydrography | Exists |
| `03_impervious_surfaces.ipynb` | Corrected imperviousness analysis | Exists |
| *04 (canopy)* | Tree canopy, land cover raster analysis | **Missing — planned for Phase 2** |
| `05_stormwater_and_sewer.ipynb` | CSS/MS4, outfalls, BMP inventory | Exists |
| *06 (historical)* | Historical waterways | **Missing — deferred pending source data** |
| `07_flood_exposure.ipynb` | Corrected flood hazard analysis | Exists |
| `08_integrated_eda.ipynb` | Cross-layer EDA, feasibility | Exists |

---

## 6. Technical Issues and Resolutions

| Issue | Phase | Resolution |
|---|---|---|
| Pre-clip area bug in flood and impervious analyses | Phase 1 | Fixed: use `geometry.area` after `gpd.clip()` |
| FEMA area reported as "7.3 km²" (was file size in MB) | Phase 1 | Corrected: SFHA = 30.79 km² |
| DOEE 100yr flood area reported as "102 km²" | Phase 1 | Corrected: 51.16 km² |
| Flow direction values reported as 1–12 | Phase 1 | Fixed: use `Resampling.nearest` for categorical rasters |
| HUC-12 service returning HTTP 500 | Phase 1 | Resolved: regional GPKG acquired manually |
| DEM not integrated | Phase 1 | Resolved: downloaded manually; hillshade generated |
| dataset_catalog.md referenced but missing | Phase 1 | Created: `docs/dataset_catalog.md` |
| Manual downloads absent from acquisition log | Phase 1 | Resolved: 4 entries added (Cat.tif, Fdr.tif, DEM, WBD GPKG) |

---

## 7. Recommended Next Phase

### Immediate priorities (Phase 2a)

1. **Create Notebook 04 (Canopy and Land Cover):** Tree canopy column inspection,
   temporal comparison 2015 vs 2020, relationship to imperviousness.
2. **Acquire NLCD or Chesapeake Bay Program 1-m land cover** for complete three-way
   breakdown (impervious / tree canopy / other pervious).
3. **Investigate DOEE flood model methodology** to understand whether the SFHA gap
   (51.16 − 30.79 = 20.4 km²) is primarily pluvial, riverine, or tidal.
4. **Historical waterway mapping:** Download USGS Historical Topo GeoTIFFs from TopoView
   (1892, 1901 editions) and begin QGIS overlay exercise.

### Phase 2b

1. BMP spatial analysis: compare BMP density in CSS vs MS4 service areas.
2. Impervious rasterization for faster analysis.
3. Georeference Boschke 1861 map; digitize Tiber Creek alignment.
4. Flood model component investigation (contact DOEE for model documentation).
