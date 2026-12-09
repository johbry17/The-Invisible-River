# Phase 1 Independent Audit
## The Invisible River: DC's Hidden Hydrology

**Audit date:** December 2026  
**Auditor:** Independent review of Phase 1 pipeline outputs against raw source data  
**Scope:** Verification of acquisition completeness, spatial calculations, analytical findings, and pipeline reproducibility

---

## Audit Methodology

All headline figures were independently recalculated from raw source files using
`audit_numbers.py` and `audit_flood.py`, which are preserved in the project root.
Calculations use `geometry.area` on projected GeoDataFrames (EPSG:26985) rather
than any pre-existing attribute column. Results are compared against Phase 1
outputs and the `PROJECT_LAUNCH_REPORT.md`.

---

## 1. Pipeline Bug — Incorrect Area After Clipping

**Status: CORRECTED**

**Bug:** Both `src/analysis/impervious_analysis.py` and `src/analysis/flood_analysis.py`
calculated post-clip area using a pre-existing attribute column (`clipped["area_km2"].sum()`)
rather than the clipped geometry (`clipped.geometry.area.sum() / 1e6`).

After `gpd.clip()`, polygon geometries are trimmed to the clip boundary but
pre-existing attribute columns retain their original values — the full polygon
area before any clipping. For large polygons that straddle zone boundaries this
produces results that can far exceed 100% of the target zone's area.

**Evidence:**
- Subwatershed impervious percentages ranged to 3,337% in Phase 1 output
- FEMA floodplain area per watershed reached 266–335% of watershed area
- All values > 100% for any percentage metric are unphysical

**Correction:** Both modules updated to use `geometry.area.sum() / 1e6`
for all post-clip area calculations. All affected outputs re-generated.

---

## 2. FEMA Floodplain Reporting Error — File Size Confused with Area

**Status: CORRECTED**

**Error:** Phase 1 `PROJECT_LAUNCH_REPORT.md` stated:
> "FEMA 2023 floodplain area: approximately 7.3 km²"

The file `floodplains_2023.geojson` is **7.27 MB** in size. The figure "~7.3 km²"
appears to have been derived from the file size rather than from a spatial
calculation. No plausible geometric calculation produces 7.3 km² for the
DC FEMA floodplain layer.

**Actual FEMA 2023 floodplain breakdown:**
| FLD_ZONE | Zone type | Features | Area (km²) |
|---|---|---|---|
| AE | 1% annual chance (w/ BFE) | 37 | 30.60 |
| A | 1% annual chance (no BFE) | 12 | 0.19 |
| X | 500-yr / minimal hazard | 353 | 146.65 |
| **SFHA total** | **Zone A + AE** | **49** | **30.79** |
| **All zones** | **Full layer** | **402** | **177.44** |

The FEMA layer covers all of DC in polygons of varying flood risk classification.
The Zone X polygons (minimal hazard) account for 146.65 km² and must not be
included in any comparison with the DOEE 100-year flood model.

**Correction:** The flood analysis now creates an SFHA-filtered layer
(`floodplains_2023_sfha`) automatically. All reporting now distinguishes
SFHA (30.79 km²) from the full layer (177.44 km²).

---

## 3. DOEE 100-Year Flood Model Area

**Status: CORRECTED**

**Error:** Phase 1 reported DOEE Integrated Flood Model 100-year as "~102 km²".
This was derived from the pre-existing attribute `area_km2` column summed
after clipping (the same pre-clip area bug as §1).

**Correct value (geometry.area):**
- DOEE 100-year model: **51.16 km²**
- DOEE 1-year model: **21.04 km²**

**Updated comparison:**
| Layer | Area (km²) | Notes |
|---|---|---|
| FEMA SFHA (Zone A+AE) | 30.79 | Regulatory 100-year flood zone |
| DOEE Integrated Model 100-year | 51.16 | DOEE urban flood model |
| DOEE Integrated Model 1-year | 21.04 | Chronic flood risk |
| Tidal Shoreline Hazard | 22.67 | Potomac/Anacostia tidal |
| Hurricane Storm Surge | 16.21 | Storm surge scenarios |

The DOEE model covers 66% more area than the FEMA SFHA (51.16 vs 30.79 km²).
This difference represents areas with DOEE-modelled flood exposure not captured
by FEMA's regulatory mapping. The claim from Phase 1 that the difference was
due to "pluvial flooding" is **not established** from the available metadata;
the DOEE model's methodology and components require further investigation.

---

## 4. DC Impervious Surface Area — DC Total

**Status: VERIFIED**

The DC-wide totals are confirmed by independent recalculation:

| Metric | Phase 1 | Audit | Verdict |
|---|---|---|---|
| DC boundary area | 177.46 km² | 177.456 km² | ✓ Verified |
| Impervious area (2025) | 72.52 km² | 72.517 km² | ✓ Verified |
| Impervious % | 40.9% | 40.86% | ✓ Verified (rounding) |

The DC boundary area of 177.46 km² includes the Potomac and Anacostia River
water surfaces within DC's jurisdiction. It is not land-only. DC's commonly
cited land-only area is approximately 158–160 km².

**Limitation:** The impervious percentage (40.86%) therefore uses total
jurisdictional area (land + water) as the denominator. If a land-only
denominator were used, the percentage would be higher (~45–47%, depending
on the water area extent used). Both denominators are defensible; the
choice should be explicitly stated in any publication.

---

## 5. Impervious by Major Watershed

**Status: CORRECTED**

| Watershed | Phase 1 | Corrected | Difference |
|---|---|---|---|
| Rock Creek | 39.7% | **38.6%** | −1.1 ppts |
| Anacostia River | 46.8% | **45.7%** | −1.1 ppts |
| Potomac River | 37.8% | **36.6%** | −1.2 ppts |

Differences of 1–2 percentage points result from the pre-clip area bug.
For large datasets of small polygons (impervious parcels), most polygons
are entirely within one watershed, so the error is small but non-zero.

**Corrected conclusion:** Anacostia River watershed is the most impervious
(45.7%), Rock Creek is intermediate (38.6%), and Potomac direct drainage is
least impervious (36.6%).

---

## 6. Subwatershed Imperviousness

**Status: CORRECTED (was catastrophically wrong)**

Phase 1 subwatershed values included max=3,337% and mean=154% — unphysical.
The corrected analysis (re-run after bug fix) produces values in the range
5–80%, with the median at approximately 40%. Detailed subwatershed values
are in `outputs/tables/impervious_by_watershed.csv`.

---

## 7. BMP Inventory (58,226 records)

**Status: VERIFIED with important qualification**

| Check | Result |
|---|---|
| Feature count | 58,226 ✓ |
| Duplicate BMP_ID_NUMBER | 2 duplicates — negligible |
| Null BMP_ID_NUMBER | 0 |
| Distinct installations | Cannot be confirmed from available data |

**Qualification:** The 58,226 "features" are records in DOEE's BMP tracking
database. The top categories are:
- Shade Tree: 14,559 (25.0%)
- Tree planting: 9,200 (15.8%)
- Rain Barrel: 7,784 (13.4%)
- Bayscaping: 4,405 (7.6%)
- Traditional bioretention: 2,102 (3.6%)
- Permeable pavers: 1,186 (2.0%)

**Approximately 61% of records are trees, rain barrels, or landscaping**
interventions. These are legitimate stormwater BMPs (trees intercept
precipitation; rain barrels reduce runoff), but they differ substantially
in scale and stormwater benefit from engineered capital BMPs
(bioretention cells, underground cisterns, permeable pavement).

**Correction to Phase 1 language:** Describing 58,226 as "installations"
is accurate as a count of records; it should not be interpreted as 58,226
equivalent green infrastructure facilities.

---

## 8. Terrain Rasters — Flow Direction Encoding

**Status: CORRECTED**

**Error:** Phase 1 `terrain_analysis.py` and the terrain map reported Fdr
unique values as [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]. These are
artefacts of bilinear resampling applied to a categorical integer raster.
The actual D8 encoding uses powers of 2: 1=E, 2=SE, 4=S, 8=SW, 16=W,
32=NW, 64=N, 128=NE (plus 255 for boundary pixels).

**Consequence:** The flow direction visualization in the Phase 1 terrain map
was likely blank or corrupted because the direction remapping lookup table
used exact powers-of-2 matches, which bilinear interpolation destroys.

**Correction:** `dem_analysis.py` reads Fdr with `Resampling.nearest` to
preserve discrete values. Corrected terrain map regenerated.

---

## 9. DEM Integration

**Status: NEW — added this phase**

The 1-meter LiDAR DEM (`demaoi.tif`, 7.28 GB) was manually downloaded and
placed in `data/raw/elevation/dem_tif/`. It is co-registered with Cat.tif
and Fdr.tif:
- Same CRS: EPSG:26985 (Maryland State Plane, metres)
- Same dimensions: 44,419 × 40,709 pixels
- Same bounds: 369722–414141 E, 124640–165349 N
- Same resolution: 1.000 × 1.000 m

Elevation range: −2.87 m to 172.59 m (above NAVD88, approximately).
Valid pixels: 41.4% (remainder is NoData outside the study extent).

A 2048-pixel hillshade was derived and stored at `data/interim/dc_hillshade.tif`
(15.7 MB, float32). This is an analytical intermediate product, not a
publication-quality cartographic hillshade.

---

## 10. HUC-12 Boundaries

**Status: NEW — added this phase**

The USGS WBD Region 02 GeoPackage (683 MB) was manually downloaded and
placed at `data/raw/hydrology/WBD_02_HU2_GPKG/WBD_02_HU2_GPKG.gpkg`.

**Processed output:** `data/processed/huc12_dc.gpkg`
- Layer `huc12_primary`: 7 HUC-12 units containing DC territory
- Layer `huc12_context`: 6 adjacent HUC-12 units for regional drainage context

**Primary units (contain DC territory):**
| HUC-12 | Name | Area (km²) | States |
|---|---|---|---|
| 020700100103 | Pimmit Run-Potomac River | 102.85 | DC,MD,VA |
| 020700100201 | Northwest Branch Anacostia River | 138.21 | DC,MD |
| 020700081005 | Nichols Run-Potomac River | 151.56 | DC,MD,VA |
| 020700100301 | Fourmile Run-Potomac River | 105.68 | DC,MD,VA |
| 020700100307 | Little Hunting Creek-Potomac River | 107.62 | DC,MD,VA |
| 020700100102 | Lower Rock Creek | 98.88 | DC,MD |
| 020700100204 | Lower Anacostia River | 101.74 | DC,MD |

**Note:** USGS StreamStats documentation cited 6 DC HUC-12 units; this analysis
identifies 7, with "Little Hunting Creek-Potomac River" as the additional unit.
All DC HUC-12 units extend substantially into MD and/or VA — none are
entirely within DC. This is an important geographic fact: DC does not contain
complete watershed units at any HUC scale.

---

## 11. Notebooks 04 and 06 — Investigation

**Finding:** Notebooks 04 and 06 were never created in Phase 1.

Analysis of the Phase 1 build script (`build_notebooks.py`) confirms:
only notebooks 01, 02, 03, 05, 07, 08 were built. No plan was documented
for notebooks 04 and 06.

**Intended subjects (from task specification):**
- Notebook 04: Canopy and Land Cover (raster inspection, zonal statistics, tree canopy, perviousness)
- Notebook 06: Historical Waterways (historical data inspection, feature classification, historical maps)

**Assessment:**
- Notebook 04 (canopy): The tree canopy summary GeoJSONs exist as raw data,
  and the tree canopy column inspection was partially handled in `08_integrated_eda.ipynb`.
  A dedicated notebook is warranted given the raster analysis potential and temporal
  comparison (2015 vs 2020 data). **Recommend creation.**
- Notebook 06 (historical): No digitized historical waterway data was acquired.
  A notebook cannot be meaningfully populated without source data.
  **Recommend deferring** until at minimum the historical research reconnaissance
  is complete (see `docs/HISTORICAL_HYDROLOGY_RESEARCH.md`).

---

## 12. Acquisition Log Gaps

**Status: CORRECTED this phase**

The following datasets were manually downloaded but absent from the acquisition log:
- `demaoi.tif` (LiDAR DEM)
- `WBD_02_HU2_GPKG.gpkg` (WBD Region 02)

The StreamStats rasters Cat.tif and Fdr.tif were downloaded via
`Invoke-WebRequest` in Phase 1 but also not in the log.

Updated entries added for all four datasets. See `data/metadata/acquisition_log.json`.

---

## 13. Missing Documentation Files

**Status: CORRECTED this phase**

| File | Phase 1 status | Resolution |
|---|---|---|
| `docs/dataset_catalog.md` | Referenced in README and report but never created | Created this phase |
| `docs/PHASE_1_AUDIT.md` | Did not exist | This document |
| `docs/HISTORICAL_HYDROLOGY_RESEARCH.md` | Did not exist | Created this phase |

---

## 14. Verified vs Unverified Claims Summary

| Claim | Verdict | Notes |
|---|---|---|
| DC area: 177.46 km² | ✓ Verified | Includes water surfaces |
| Impervious area: 72.52 km² | ✓ Verified | Geometry.area agrees |
| Impervious %: 40.9% | ✓ Verified (40.86%) | Denominator includes water |
| 3 major watersheds | ✓ Verified | Rock Creek, Anacostia, Potomac |
| 188 TMDL subwatersheds | ✓ Verified | 3 had invalid geom (repaired) |
| BMP count: 58,226 | ✓ Verified | 2 duplicate IDs; see §7 qualification |
| FEMA area: ~7.3 km² | ✗ Incorrect | 30.79 km² SFHA; 7.3 was file size in MB |
| DOEE 100yr: ~102 km² | ✗ Incorrect | 51.16 km² (pre-clip area bug) |
| Watershed imperviousness | ✓ Corrected | Off by 1–2 ppts; now fixed |
| Subwatershed imperviousness | ✗ Incorrect | Values > 100% impossible; now fixed |
| Fdr values 1–12 | ✗ Incorrect | D8 powers-of-2 (1–128); resampling artefact |
| "DOEE covers more area than FEMA due to pluvial flooding" | ⚠ Qualified | 51 > 31 km² confirmed; "pluvial" attribution unverified |

---

## 15. Remaining Issues and Limitations

1. **DC impervious denominator ambiguity**: 177.46 km² includes water surfaces.
   A land-only impervious percentage cannot be computed without a water-mask layer.
   This should be resolved before publication.

2. **Geometry repair consequences**: 176 invalid geometries in impervious_2025,
   3,839 in flood_model_100yr, 1,946 in flood_model_1yr were repaired with
   `make_valid()`. The impact on area calculations is unknown but likely small.
   DOEE source data quality should be noted as a limitation.

3. **DOEE flood model methodology**: The model's components (riverine, pluvial,
   tidal) and their relative contributions are not documented in the available
   layer attributes. The `DEPTH` field provides flood depth (0.5–3.0 ft/m);
   the depth unit (feet or metres) requires confirmation from DOEE documentation.

4. **Impervious % with water denominator**: Values reported for all units
   use the total watershed area (including any water bodies within the watershed)
   as the denominator. This is consistent across all watersheds but slightly
   understates the fraction of land that is impervious.

5. **HUC-12 not integrated into impervious/flood analysis**: This phase adds the
   HUC-12 processed layer but does not update the by-watershed analysis to use
   HUC-12 as an analytical unit. This is appropriate work for Phase 2.

6. **Terrain analysis terrain_analysis.py**: The original Phase 1 module has
   the same bilinear/nearest resampling bug. It is superseded by `dem_analysis.py`
   but still exists in `src/analysis/terrain_analysis.py`. It should be deprecated
   or removed to avoid confusion.
