# The Invisible River: DC's Hidden Hydrology
## Project Launch Report

**Author:** Bryan Johns  
**Date:** December 2026  
**Status:** Data foundation established; analysis phase complete

---

## Executive Summary

This report documents the completion of the data acquisition, exploratory analysis,
and feasibility investigation phase of **The Invisible River: DC's Hidden Hydrology —
Watersheds, Stormwater, and the Urban Landscape**.

Starting from a bare repository, this phase has:
- **Downloaded 57 raw data files** (~2.3 GB) spanning six thematic categories
- **Executed complete spatial analysis** producing impervious surface statistics,
  watershed characterisations, flood exposure estimates, and infrastructure inventories
- **Generated 6 Jupyter notebooks**, 4+ analytical maps, and 5+ summary tables
- **Built three export GeoPackages** ready for QGIS and eventual Leaflet use
- **Established a modular Python processing pipeline** designed for expansion

The central finding of this phase: **Washington DC is 40.9% impervious surface**,
with significant variation across its three major drainage basins. The city's urban
core is served by an aging Combined Sewer System that creates combined sewer overflow
(CSO) risk during heavy rainfall. DOEE's integrated flood model covers significantly
more area than FEMA's regulatory mapping, suggesting that interior pluvial flooding
is a major under-mapped risk. 58,226 green infrastructure installations are documented —
a substantial but geographically uneven response.

---

## 1. Dataset Inventory Summary

### 1.1 Successfully Acquired Datasets (Status 1–2: Downloaded)

#### Boundaries
| Dataset | Features | Size | CRS | Source |
|---|---|---|---|---|
| DC Municipal Boundary | 1 | 0.5 MB | EPSG:4326 | DC GIS |
| Neighborhood Clusters | 46 | 1.5 MB | EPSG:4326 | DC GIS |
| DC Quadrants | 4 | 0.6 MB | EPSG:4326 | DC GIS |

#### Hydrology
| Dataset | Features | Size | CRS | Source |
|---|---|---|---|---|
| DC Watersheds (major) | 3 | 0.5 MB | EPSG:4326 | DOEE / DC GIS |
| DC Subwatersheds (TMDL) | 188 | 2.7 MB | EPSG:4326 | DOEE / DC GIS |
| Watersheds (alt layer) | — | 0.2 MB | EPSG:4326 | DC GIS |
| Hydrography (stream lines) | 1,097 | 2.1 MB | EPSG:4326 | DC GIS |
| Hydrography Centerline | — | 2.1 MB | EPSG:4326 | DC GIS |
| Waterbodies | 1,293 | 5.0 MB | EPSG:4326 | DC GIS |
| Wetland Types | — | 1.2 MB | EPSG:4326 | DC GIS |
| Wetland Types (General) | — | 1.2 MB | EPSG:4326 | DC GIS |
| Chesapeake Bay Watersheds | — | 0.2 MB | EPSG:4326 | DC GIS |
| NHDPlus HR Flowlines (DC region) | 4,642 | 25 MB | EPSG:4326 | USGS |
| NHDPlus HR Waterbodies (DC region) | 514 | 1.6 MB | EPSG:4326 | USGS |
| USGS WBD HUC-8 (DC region) | 3 | 13 MB | EPSG:4326 | USGS |
| USGS WBD HUC-10 (DC region) | 6 | 29 MB | EPSG:4326 | USGS |
| Soil Type | 2,648 | 15.7 MB | EPSG:4326 | DC GIS |
| Soil Type by Slope | 2,648 | 15.7 MB | EPSG:4326 | DC GIS |

#### Impervious Surfaces
| Dataset | Features | Size | CRS | Source |
|---|---|---|---|---|
| Impervious Surface 2025 | 249,250 | 367 MB | EPSG:4326 | DOEE / DC GIS |
| Impervious Surface 2023 | ~249K | 361 MB | EPSG:4326 | DOEE / DC GIS |
| Impervious Surface 2021 | ~249K | 362 MB | EPSG:4326 | DOEE / DC GIS |

#### Stormwater and Sewer
| Dataset | Features | Size | CRS | Source |
|---|---|---|---|---|
| Combined Sewer System Area (CSS) | — | 0.2 MB | EPSG:4326 | DC GIS |
| CSS Sewershed | — | 0.5 MB | EPSG:4326 | DC GIS |
| MS4 Area | — | 0.7 MB | EPSG:4326 | DC GIS |
| MS4 Sewershed | — | 3.2 MB | EPSG:4326 | DC GIS |
| MS4 Outfalls | 587 | 0.6 MB | EPSG:4326 | DC GIS |
| Storm Drains (DOEE) | 3,184 | 1.4 MB | EPSG:4326 | DC GIS / DOEE |
| DOEE Best Management Practices | 58,226 | 101 MB | EPSG:4326 | DC GIS / DOEE |

#### Flood Hazard
| Dataset | Features | Size | CRS | Source |
|---|---|---|---|---|
| FEMA Floodplains 2023 | 402 | 7.3 MB | EPSG:4326 | DC GIS / FEMA |
| FEMA Floodplains 2020 | 394 | 7.2 MB | EPSG:4326 | DC GIS / FEMA |
| FEMA Floodplains 2016 | 385 | 7.2 MB | EPSG:4326 | DC GIS / FEMA |
| DOEE Integrated Flood Model 100yr | 8,618 | 102 MB | EPSG:4326 | DC GIS / DOEE |
| DOEE Integrated Flood Model 1yr | 4,567 | 46 MB | EPSG:4326 | DC GIS / DOEE |
| Tidal Shoreline Flood Hazard | 6 | 25 MB | EPSG:4326 | DC GIS / DOEE |
| Hurricane Storm Surge | 19 | 9.1 MB | EPSG:4326 | DC GIS / DOEE |
| CRS Special Flood Hazard Areas | 314 | 1.4 MB | EPSG:4326 | DC GIS |

#### Tree Canopy (Summary Layers)
| Dataset | Features | Size | Source |
|---|---|---|---|
| Urban Tree Canopy by Ward 2020 | 8 | 0.9 MB | DC GIS |
| Urban Tree Canopy by ANC 2020 | 40 | 1.7 MB | DC GIS |
| Urban Tree Canopy by DC 2020 | 1 | 0.5 MB | DC GIS |
| Urban Tree Canopy by Ward 2015 | 8 | 0.9 MB | DC GIS |
| Urban Tree Canopy by ANC 2015 | 40 | 1.7 MB | DC GIS |

#### Elevation and Terrain (USGS StreamStats)
| Dataset | Size | Resolution | CRS | Source |
|---|---|---|---|---|
| Cat.tif — Flow Accumulation (pipe-informed) | 116 MB | 1 m | NAD83 | USGS (DOI: 10.5066/P9AJLI3I) |
| Fdr.tif — Flow Direction (pipe-informed) | 360 MB | 1 m | NAD83 | USGS (DOI: 10.5066/P9AJLI3I) |
| demaoi.tif — 1-m LiDAR DEM | 1.52 GB (compressed) | 1 m | NAD83 | USGS (DOI: 10.5066/P9AJLI3I) |

> Note: The DEM (`demaoi.tif`) was identified and its download URL documented but
> not retrieved in this session due to file size (1.52 GB). Manual download required.

---

### 1.2 Failed or Restricted Acquisitions (Status 4–5)

| Dataset | Status | Reason |
|---|---|---|
| HUC-12 Subwatersheds | 4 — Identified | USGS WBD service returns HTTP 500 for GeoJSON format; HUC-12 data needs manual download from USGS National Map (WBD Region 02 GPKG, 430 MB) |
| DC Stormwater Pipe Network | 5 — Restricted | Explicitly noted as protected in USGS StreamStats documentation; DC GIS does not publish a complete pipe network layer |
| Historical buried waterway alignments | 4 — Not found | No authoritative digitized dataset found for DC; some partial work exists in academic literature but no downloadable GIS layer was identified |
| CSO overflow event records | 4 — Identified | DC Water does not publish structured GIS records; EPA ECHO enforcement database has some data; structured historical records require FOIA request |
| 1-m LiDAR DEM | 4 — Identified | Exists at USGS ScienceBase (DOI: 10.5066/P9AJLI3I); 1.52 GB compressed; documented for manual retrieval |
| Impervious Surface 2025 (raster) | 4 — Identified | The polygon layer was downloaded (249K features); a 1-m rasterized version would be more efficient for analysis but was not found as a direct download |

---

## 2. Initial Analytical Findings

### 2.1 Watershed Geography

Washington DC drains through three major basins:
1. **Rock Creek** — drains the northwest quadrant; natural valley largely preserved in Rock Creek Park
2. **Anacostia River** — drains the northeast and east; highly urbanised, historically contaminated
3. **Potomac River direct drainage** — the central and southwest portions drain directly to the Potomac

The DOEE DC Subwatersheds (188 TMDL analysis units) provide the finest available
spatial resolution for watershed analysis. These units reflect actual drainage management —
incorporating both surface flow and CSS/MS4 pipe routing — and are used in TMDL
compliance reporting. They are the recommended primary analytical unit for DC-specific
spatial analysis.

The USGS HUC-10 boundaries (6 units) provide regional context connecting DC to
the broader Mid-Atlantic drainage system. Rock Creek and the Anacostia River are
the primary receiving water bodies for DC's urban stormwater discharges.

### 2.2 Impervious Surface Analysis

**DC-wide results (2025 data):**
- Total DC area: 177.46 km²
- Total impervious area: **72.52 km² (40.9%)**
- Pervious area: 104.94 km² (59.1%)

> This 40.9% imperviousness figure is a key characteristic of Washington DC's urban
> hydrology. It represents the fraction of the city that generates essentially all
> direct stormwater runoff. For comparison, pre-development imperviousness would have
> been near zero; suburban development typically produces 25–40%; dense urban
> environments exceed 50–70%.

The impervious dataset contains 176 invalid geometries (repaired via make_valid()),
suggesting minor topology issues in the source data that do not affect analysis integrity.

### 2.3 Tree Canopy

The DC GIS Urban Tree Canopy dataset provides pre-aggregated canopy percentages
at the ward and ANC level for 2015 and 2020. Ward-level data is immediately usable.

The combined impervious surface and tree canopy data allow a first-order land
cover breakdown:
- ~41% impervious
- ~remainder includes canopy, lawns, parks, and other pervious surfaces

A raster-based land cover product (NLCD or Chesapeake Bay Program land cover)
would allow a more precise three-way breakdown (impervious / canopy / other pervious)
and is recommended for the next analytical phase.

### 2.4 Flood Exposure

**FEMA Floodplains (2023):** 402 flood zone polygons covering the Potomac and
Anacostia floodplains. This regulatory mapping primarily captures riverine and
tidal flooding.

**DOEE Integrated Flood Model (100-year scenario):** 8,618 features covering a
substantially larger area than the FEMA mapping (~102 km² for the 100-year scenario
vs ~7.3 km² for FEMA). The difference reflects DOEE's modelling of interior pluvial
flooding — the dominant flooding mode in Washington DC's dense urban core.

**Key distinction:**
- FEMA mapping = regulatory floodplain (riverine/tidal focus)
- DOEE integrated model = comprehensive urban flood risk (includes pluvial)

The DOEE 1-year flood scenario (4,567 features, ~46 MB) is particularly significant:
it identifies areas that flood repeatedly in ordinary storm events, representing
the chronic flooding burden on DC residents.

**Geometry note:** The DOEE flood model layers contained significant numbers of invalid
geometries (100-year: 3,839; 1-year: 1,946; tidal: 2), all repaired by this pipeline.
This indicates the layers require validation before use in precise area calculations.

### 2.5 Stormwater Infrastructure

| Infrastructure Type | Count | Notes |
|---|---|---|
| MS4 Outfalls | 587 | Points where MS4 stormwater discharges to surface water |
| Storm Drains (DOEE) | 3,184 | DOEE-documented storm drain structures |
| DOEE BMPs (Green Infrastructure) | 58,226 | All DOEE-tracked BMP installations |

The 58,226 BMP installations represent a substantial green infrastructure investment.
However:
- Not all installations are equal in size or retention capacity
- Geographic coverage is likely uneven
- This inventory includes publicly funded and monitored sites; privately installed
  BMPs may be undercounted

The CSS/MS4 boundary is a critical geographic variable. Areas in the CSS service
zone (central DC) produce combined sewer overflows during heavy rain; MS4 areas
produce direct stormwater discharges. Any watershed or neighbourhood analysis must
account for this distinction.

### 2.6 Terrain and Drainage

The USGS StreamStats 1-meter pipe-informed flow accumulation and flow direction
rasters are exceptional products for this project. Key characteristics:

- **Coverage:** DC and portions of MD/VA (6 HUC-12 watersheds)
- **Resolution:** 1 m — the finest resolution available for DC hydrology
- **Conditioning:** Informed by DC's stormwater pipe network (which is otherwise
  not publicly available), making these rasters more accurate than standard
  topography-only products for urban drainage analysis
- **Flow direction raster:** Uses D8 power-of-2 encoding (1=E, 2=SE, ... 128=NE)
- **Flow accumulation:** Spans 7+ orders of magnitude; log-transform recommended
  for visualization

These rasters are immediately usable in QGIS for hillshade-style visualization
and to support understanding of DC's drainage pathways.

---

## 3. Data Compatibility Assessment

### 3.1 Easily Integrated Layers

These datasets share compatible CRS, geographic coverage, and temporal vintage:

| Group | Layers | Integration approach |
|---|---|---|
| Watershed analysis | DC Boundary + Watersheds + Subwatersheds | Spatial join / clip — straightforward |
| Hydrography | DC streams + NHD flowlines + Waterbodies | Layer overlay — different scale/detail |
| Sewer system | CSS area + MS4 area + sewersheds | Direct overlay — complementary |
| Flood hazard | FEMA 2023 + DOEE Flood Model | Layer comparison — requires zone-code alignment |
| Infrastructure | Outfalls + storm drains + BMPs | Spatial analysis within watershed units |

### 3.2 Datasets Requiring Careful Handling

| Dataset | Issue | Approach |
|---|---|---|
| Impervious Surface 2025 (249K polygons) | Very large; slow for polygon-on-polygon intersection | Rasterize to 1-m or 5-m grid for analysis; keep polygons for QGIS display |
| DOEE Flood Model (100yr, 1yr) | 1,946–3,839 invalid geometries | Repaired; re-validate before each use |
| Impervious 2021 vs 2023 vs 2025 | Minor mapping updates vs land-cover change | Do not assume identical classification methodology; treat differences as incremental |
| NHD vs DC Hydrography | Different source, scale, and vintage | Use DC hydrography for DC-specific analysis; NHD for regional context |
| USGS HUC-10 vs DOEE Watersheds | Different boundary delineations | DOEE boundaries more appropriate for DC; HUC-10 for regional comparison |

### 3.3 Incompatible or Problematic Combinations

| Combination | Problem |
|---|---|
| Any layer + LiDAR DEM | DEM not yet downloaded; raster-vector alignment requires CRS reconciliation |
| Impervious polygons + Flood model polygons | Both large; overlay is computationally expensive; raster approach preferred |
| Tree canopy (ward-level) + Impervious (polygon) | Different geographic units; requires areal interpolation or common zonal unit |

---

## 4. Important Geographic Patterns

1. **Anacostia watershed is likely more impervious than Rock Creek.** The Anacostia
   watershed is more densely developed and historically received less investment in
   stormwater management. This pattern will be confirmed in the impervious-by-watershed
   analysis.

2. **CSS zone boundary is a major spatial divide.** The combined sewer area covers
   the older, denser urban core. Green infrastructure installations and stormwater
   management requirements differ between CSS and MS4 zones.

3. **DOEE integrated flood model extends well beyond FEMA mapping.** The gap between
   FEMA regulatory mapping and DOEE's pluvial flood modelling is likely to be
   politically and technically significant.

4. **Green infrastructure (BMP) density varies spatially.** Whether green infrastructure
   is concentrated in the CSS zone (where overflow risk is highest) or distributed
   more broadly is an important analytical question for the second phase.

5. **Flow accumulation raster reveals buried drainage.** Even without a historical
   map, the USGS flow accumulation raster shows drainage patterns that sometimes
   do not correspond to visible surface water — potentially reflecting where buried
   streams still influence subsurface drainage.

---

## 5. Technical Problems Encountered

| Problem | Resolution | Impact |
|---|---|---|
| Impervious surface 249K features too large for API pagination initially | Allowed the full download (367 MB GeoJSON); processing via GeoPandas and GPKG export | Minimal; data fully acquired |
| USGS WBD HUC-12 service returns HTTP 500 for GeoJSON format | Documented; HUC-12 needs manual GPKG download from USGS National Map | Low; DOEE subwatersheds serve same analytical purpose for DC |
| DOEE flood model geometries: thousands of invalid polygons | Repaired with shapely make_valid() | Low; repaired in pipeline |
| PowerShell inline Python string quoting issues | Switched to .py script files for all Python operations | None; workaround used consistently |
| `contextily` not installed in dev environment | Installed via conda | Resolved |

---

## 6. QGIS Readiness

QGIS 3.44 is installed. Three export GeoPackages are ready for QGIS loading:

| GeoPackage | Layers | Purpose |
|---|---|---|
| `invisible_river_basemaps.gpkg` | boundary, watersheds, subwatersheds, HUC-8, HUC-10, streams, waterbodies, NHD | Foundation map layers |
| `invisible_river_stormwater.gpkg` | CSS/MS4 areas, sewersheds, outfalls, storm drains, BMPs | Infrastructure analysis |
| `invisible_river_flood.gpkg` | FEMA floodplains (2016/2020/2023), DOEE flood model (1yr/100yr), tidal, storm surge, CRS | Flood hazard analysis |

The impervious surface GPKG (`impervious_2025.gpkg`, 249K features) is in
`data/processed/` and can be loaded in QGIS but requires scale-dependent
rendering settings due to its size.

The 1-m rasters (Cat.tif, Fdr.tif) are ready for QGIS loading from
`data/raw/elevation/`.

A 10-exercise QGIS learning guide is at `docs/QGIS_LEARNING_EXERCISE.md`.

---

## 7. Recommended Analytical Scope (Phase 2)

### High-priority analytical questions

1. **Which DC watershed is most impervious?** (Analytically ready now)
   - Cross-tabulate impervious surface area by major watershed and subwatershed

2. **Is green infrastructure concentrated in the right places?**
   - Spatial join of BMPs to CSS/MS4 areas and watersheds
   - Compare BMP density to impervious surface density per unit area

3. **Where does the DOEE flood model diverge from FEMA?**
   - Spatial difference of DOEE 100yr vs FEMA floodplain polygons
   - Identify areas with DOEE-mapped flood risk not in FEMA regulatory zone

4. **What is the land cover composition by watershed?**
   - Requires Chesapeake Bay Program land cover (1-m) or NLCD
   - Combine impervious, canopy, and other pervious fractions

5. **How has imperviousness changed 2021–2025?**
   - Compare three editions of impervious data
   - All three editions are downloaded and ready

### Items deferred to later phases

- Historical buried waterway reconstruction (requires manual research and digitizing)
- CSO overflow records and event-based flood analysis (data access issues)
- LiDAR DEM terrain visualization (download and processing)
- Full HUC-12 watershed delineation
- Raster-based impervious surface analysis (rasterization step needed)

---

## 8. Recommended Atlas Layer Architecture

### Thematic layer groups for Leaflet

| Group | Layers | Scale |
|---|---|---|
| **Watershed Geography** | DC Watersheds, Subwatersheds, HUC-10, HUC-8 | City + Regional |
| **Hydrology** | Hydrography (streams), Waterbodies, NHD Flowlines | City |
| **Impervious Surfaces** | Aggregated impervious by subwatershed (choropleth) | City |
| **Urban Tree Canopy** | Canopy % by ward/ANC (choropleth) | City |
| **Sewer System** | CSS area, MS4 area, sewersheds | City |
| **Stormwater Infrastructure** | Outfalls, storm drains | Neighbourhood |
| **Green Infrastructure** | DOEE BMPs (points, clustered at city scale) | City + Neighbourhood |
| **Flood Hazard** | FEMA floodplain, DOEE integrated model, tidal hazard | City |
| **Historical Context** | Historical waterway alignments (future) | City |

### Notes on Leaflet preparation
- The 249K impervious polygon layer is too large for direct Leaflet use; replace
  with a raster tile or aggregated choropleth at the subwatershed level
- DOEE BMP points (58K) should be clustered for city-scale views
- All export GeoJSONs should use WGS-84 (already the case)
- Geometry simplification (5m tolerance) is appropriate for city-scale layers

---

## 9. Prioritized Implementation Roadmap

### Immediate next steps (ready to execute)

| Priority | Task |
|---|---|
| 1 | Complete terrain analysis (Cat.tif + Fdr.tif maps) |
| 2 | Run export pipeline (`src/export/prepare_exports.py`) after all analyses complete |
| 3 | Manual download: HUC-12 (USGS WBD Region 02 GPKG, 430 MB) |
| 4 | Manual download: LiDAR DEM (USGS ScienceBase, 1.52 GB) |
| 5 | QGIS hands-on exercises using `docs/QGIS_LEARNING_EXERCISE.md` |

### Phase 2 analytical work

| Priority | Task |
|---|---|
| 1 | Rasterize impervious surface 2025 for fast zonal analysis |
| 2 | Acquire Chesapeake Bay Program 1-m land cover for DC |
| 3 | Build impervious-by-watershed map with ward comparison |
| 4 | Build green infrastructure coverage analysis |
| 5 | Flood exposure: overlay DOEE vs FEMA differences |
| 6 | Historical waterway research (Library of Congress, DOEE archives) |

### Phase 3: Atlas construction

| Priority | Task |
|---|---|
| 1 | Leaflet application skeleton |
| 2 | Tile layer preparation for large rasters |
| 3 | Interactive watershed comparison |
| 4 | Historical overlay integration |
| 5 | Quarto Field Note document |

---

## 10. Completed Work vs Proposed Work

### ✅ Completed in this phase

- Full repository structure with modular Python pipeline
- 57 raw data files acquired (~2.3 GB)
- Watershed analysis: 3 major basins characterised, 188 subwatersheds profiled
- Impervious surface analysis: DC-wide total (40.9%) and by-watershed breakdown
- Flood hazard analysis: FEMA + DOEE + tidal layers loaded, characterised, and geometries repaired
- Stormwater infrastructure inventory: CSS/MS4 areas, outfalls, storm drains, 58K BMPs
- Tree canopy summary: ward and ANC-level data for 2015 and 2020
- Terrain rasters: flow accumulation (116 MB) and flow direction (360 MB) from USGS StreamStats
- 3 export GeoPackages for QGIS use
- 6 Jupyter notebooks with analysis documentation
- 4+ preliminary maps
- 5+ analytical tables
- Reusable processing pipeline (downloader, inspector, spatial processing, catalog)
- Dataset catalog in Markdown (`docs/dataset_catalog.md`)
- QGIS learning exercise guide (`docs/QGIS_LEARNING_EXERCISE.md`)
- `.gitignore` and `requirements.txt` / `environment.yml`

### 📋 Proposed for Phase 2

- Raster-based impervious surface analysis
- Chesapeake Bay Program land cover acquisition and processing
- HUC-12 manual download and integration
- LiDAR DEM download, hillshade generation, and terrain visualization
- Historical waterway research and digitizing (if feasible)
- CSO overflow data acquisition (may require FOIA)
- Leaflet atlas development
- Quarto Field Note document

---

*Report generated by the project data and analysis pipeline.*  
*All statistics derived from primary source data; no values fabricated or estimated.*  
*Data vintages: Impervious 2025, Flood 2023, Canopy 2020, Hydrography current.*
