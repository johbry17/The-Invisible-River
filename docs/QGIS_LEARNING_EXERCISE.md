# QGIS Learning Exercise: The Invisible River

**Purpose:** Practical hands-on exercises using the actual datasets acquired for this project.
Complete these exercises in order — each builds on the previous.

**Software:** QGIS 3.44 (installed)  
**Data location:** `data/exports/vector/` and `data/raw/elevation/`

---

## Before You Start

1. Open QGIS
2. Create a new project: **Project → New**
3. Set the project CRS: **Project → Properties → CRS → EPSG:26985** (NAD83 / Maryland)
4. Save the project as: `qgis/invisible_river.qgz`

---

## Exercise 1: Loading Watershed Boundaries

**Files:** `data/exports/vector/invisible_river_basemaps.gpkg`

1. **Layer → Add Layer → Add Vector Layer**
   - Source: `invisible_river_basemaps.gpkg`
   - Add these layers: `dc_boundary`, `dc_watersheds`, `dc_subwatersheds`

2. **Inspect attributes:**
   - Right-click `dc_watersheds` → Open Attribute Table
   - Identify the name field (look for `WSHEDNAME` or `NAME`)
   - How many major watersheds are there? (Answer: 3)

3. **Style the watersheds:**
   - Double-click `dc_watersheds` → Symbology
   - Choose **Categorized** renderer
   - Column: select the name field
   - Click **Classify** → **OK**
   - Each watershed should be a different colour

4. **Label the watersheds:**
   - Layer Properties → Labels → Single Labels
   - Value: select the name field
   - Adjust font size to 12pt, bold

**What you should learn:** How vector polygon layers work, attribute tables,
the difference between a CRS set on the project vs on the layer, and categorical styling.

---

## Exercise 2: Inspect Layer CRS

**Goal:** Understand why CRS matters.

1. Right-click `dc_watersheds` → Properties → Information
   - Note the layer CRS (EPSG:4326 — WGS-84 geographic)
   - Note the project CRS (EPSG:26985 — projected)
   - QGIS reprojects on-the-fly; the data is stored in WGS-84

2. **Check a measurement with geographic CRS:**
   - View → Measure → Measure Area
   - Draw a polygon around DC — the measurement will be in degrees²
   - That is wrong for area calculations

3. **Reproject to Maryland State Plane for analysis:**
   - Right-click `dc_watersheds` → Export → Save Features As
   - CRS: EPSG:26985 (NAD83 / Maryland)
   - Save as `dc_watersheds_26985.gpkg`
   - Measure area again — now in m²

**What you should learn:** Why area and distance calculations must use a projected CRS.
Geographic CRS (degrees) gives meaningless area results.

---

## Exercise 3: Exploring the Elevation Rasters

**Files:** `data/raw/elevation/cat_tif/Cat.tif` and `data/raw/elevation/fdr_tif/Fdr.tif`

1. **Load Cat.tif (flow accumulation):**
   - Layer → Add Layer → Add Raster Layer
   - Navigate to `data/raw/elevation/cat_tif/Cat.tif`

2. **Style the raster:**
   - Layer Properties → Symbology
   - Render type: **Singleband pseudocolor**
   - Color ramp: **YlGnBu** (yellow-green-blue)
   - Min value: 1, Max value: use 98th percentile or 10,000
   - Tick **Clip out of range values**

3. **Understand what you see:**
   - Bright blue areas = high flow accumulation = stream channels
   - Yellow/light areas = hillslopes with low accumulation
   - The drainage network emerges from the raster without any vector lines

4. **Load Fdr.tif (flow direction):**
   - Add `Fdr.tif` as another raster layer
   - Style with Paletted/Unique Values (8 classes: 1, 2, 4, 8, 16, 32, 64, 128)
   - Each value represents a cardinal/intercardinal direction

**What you should learn:** How raster data differs from vector data,
how to interpret flow accumulation as a drainage proxy,
and what it means that this raster was conditioned by DC's stormwater pipe network.

---

## Exercise 4: Creating a Hillshade

**Prerequisite:** Exercise 3 must be complete; LiDAR DEM (`demaoi.tif`) must be downloaded
separately from USGS ScienceBase (DOI: 10.5066/P9AJLI3I) due to file size (1.52 GB).

**If you have the DEM:**
1. Load `demaoi.tif`
2. **Raster → Analysis → Hillshade**
   - Input: `demaoi.tif`
   - Azimuth: 315 (northwest light)
   - Altitude: 45
   - Output: `outputs/maps/dc_hillshade.tif`

**Using Cat.tif as a proxy hillshade (available now):**
1. Apply a colour ramp to `Cat.tif` as above
2. Set the layer opacity to 70%
3. Place a solid grey layer underneath (dc_boundary styled grey)
4. The flow accumulation pattern roughly traces the valley topography

**What you should learn:** Hillshade reveals landform in ways flat maps cannot.
The Cat.tif flow accumulation serves as a drainage proxy even without the full DEM.

---

## Exercise 5: Styling Watersheds

1. Load `dc_watersheds` and `dc_subwatersheds` from the basemaps GeoPackage
2. **Style dc_subwatersheds with a colour ramp based on area:**
   - Properties → Symbology → Graduated
   - Column: `area_km2`
   - Color ramp: RdYlGn (red = small, green = large)
   - Mode: Natural Breaks (Jenks), 5 classes
   - Apply

3. **Add watershed boundaries as a thick outline overlay:**
   - Load `dc_watersheds` above subwatersheds
   - Style as "No fill, dark border, width 1.5"

4. **Compare to the hydrography:**
   - Add `streams` from the basemaps GeoPackage
   - Style as thin blue lines
   - Do the watershed boundaries align with the stream valleys?

**What you should learn:** Graduated symbology, layer ordering,
and how watershed boundaries relate to topography and stream networks.

---

## Exercise 6: Exploring Impervious Surfaces

**File:** `data/processed/impervious_2025.gpkg` (layer: `impervious_2025`)

⚠️ **Warning:** This layer has 249,250 features. Load at a city scale first.

1. Load `impervious_2025` from the GPKG
2. QGIS may be slow rendering it at full city scale — this is normal
3. **Inspect attributes:**
   - Open Attribute Table — examine column names
   - Look for type/category fields

4. **Style by impervious type (if available):**
   - Symbology → Categorized → select the type column
   - Apply a red/orange colour scheme

5. **Set a scale-dependent visibility:**
   - Layer Properties → Rendering
   - Minimum scale: 1:50,000 (only show at large scale)
   - This prevents performance issues at city scale

**What you should learn:** Working with large polygon datasets,
scale-dependent rendering, and performance trade-offs in GIS.

---

## Exercise 7: Comparing Canopy and Imperviousness

**Files:**
- `data/raw/canopy/tree_canopy_ward_2020.geojson`
- `data/raw/canopy/tree_canopy_anc_2020.geojson`
- `data/outputs/tables/impervious_by_watershed.csv`

1. Load `tree_canopy_ward_2020` as a vector layer
2. Open the attribute table — find the canopy percentage column
3. Style by canopy percentage (graduated, Blues colour ramp)

4. **Join impervious data to ward boundaries:**
   - Load DC wards boundary (or use ANC boundaries)
   - Layer Properties → Joins
   - Join layer: impervious table (if loaded as delimited text)
   - Join field / target field: ward identifier

5. **Create a visual comparison:**
   - Side-by-side map or dual-layer approach showing:
     where canopy is high, is imperviousness low?

**What you should learn:** Attribute joins, comparison maps,
and the relationship between vegetation and impervious surfaces.

---

## Exercise 8: Historical Waterways

**Current status:** No digitized historical DC buried waterway layer was found.
This exercise is based on what is available — the hydrography and NHD datasets —
and documents the gap for future work.

1. Load `streams` and `nhd_flowlines` from the basemaps GeoPackage
2. **Compare the two stream datasets:**
   - Are they consistent in coverage?
   - Do they show the same channels?
   - How do they differ near the urban core?

3. **Historical context — visual:**
   - DC's Tiber Creek was buried in the 1870s and now flows underground below
     what is now Constitution Avenue NW
   - Load the DC boundary and overlay a historical map image (see below)

4. **Add a historical map as an image overlay (future exercise):**
   - [Library of Congress Map Viewer](https://www.loc.gov/maps/) has historical DC maps
   - Georeferencing these for QGIS overlay requires the GDAL Georeferencer plugin
   - This is a future exercise for the project

**What you should learn:** Data gaps, historical geography context,
and the difference between modern hydrography and historical drainage patterns.

---

## Exercise 9: Loading Stormwater and Green Infrastructure

1. **Load stormwater layers from:** `data/exports/vector/invisible_river_stormwater.gpkg`
   - Add: `css_area`, `ms4_area`, `ms4_outfalls`, `storm_drains_doee`, `doee_bmp`

2. **Style the sewer system areas:**
   - `css_area`: orange fill, 50% opacity
   - `ms4_area`: blue fill, 50% opacity
   - The boundary between CSS and MS4 roughly follows a historical development line

3. **Style the point layers:**
   - `ms4_outfalls`: large blue circles (8px)
   - `storm_drains_doee`: small grey dots (3px)
   - `doee_bmp`: small green dots (3px) — there are 58,226 of them

4. **Performance note:** `doee_bmp` (58K points) will slow rendering —
   set a minimum scale of 1:25,000 for visibility

5. **Spatial exploration questions:**
   - Are most outfalls concentrated along the Anacostia or Potomac?
   - Is green infrastructure (BMP) distributed uniformly across CSS and MS4 areas?
   - Where are storm drains densest?

**What you should learn:** Point layer styling, working with large point datasets,
spatial patterns in urban stormwater infrastructure.

---

## Exercise 10: Creating a Print Layout Map

1. **Prepare a "DC Watersheds and Impervious Surfaces" map:**
   
   Layer order (bottom to top):
   - DC boundary (grey fill)
   - Impervious surfaces (red, 60% opacity, only if performance allows)
   - Streams (blue lines)
   - Waterbodies (blue fill)
   - DC subwatersheds (no fill, purple border 0.5px)
   - DC watersheds (no fill, black border 2px)

2. **Open Print Layout:** Project → New Print Layout
   - Name: "Watersheds and Imperviousness"

3. **Add map frame:** Add Item → Add Map
   - Draw a rectangle for the map

4. **Set scale:** In Item Properties, set scale to 1:150,000

5. **Add elements:**
   - Add Item → Add Label (title: "Washington DC — Watersheds and Impervious Surfaces")
   - Add Item → Add Scale Bar (units: metres)
   - Add Item → Add North Arrow
   - Add Item → Add Legend (remove unneeded items)

6. **Export:**
   - Layout → Export as Image → PNG, 300 DPI
   - Save to `outputs/maps/dc_watersheds_print.png`

**What you should learn:** Print layout composition, cartographic elements,
scale, and export settings for publication-quality maps.

---

## QGIS Project Setup Checklist

After completing the exercises, your QGIS project should have:

- [ ] All basemap layers (boundary, watersheds, subwatersheds, streams, waterbodies)
- [ ] Impervious surface layer with scale-dependent rendering
- [ ] Stormwater infrastructure layers (CSS/MS4 areas, outfalls, drains, BMPs)
- [ ] Flood hazard layers from `invisible_river_flood.gpkg`
- [ ] Tree canopy summary layers
- [ ] Flow accumulation raster (Cat.tif)
- [ ] Sensible layer groups in the layer panel
- [ ] Project saved as `qgis/invisible_river.qgz`

## Loading Flood Layers

**File:** `data/exports/vector/invisible_river_flood.gpkg`

Add these layers:
- `floodplains_2023` — FEMA NFHL regulatory floodplain (blue)
- `flood_model_100yr` — DOEE 100-year integrated flood model (dark red)
- `flood_model_1yr` — DOEE 1-year scenario (light orange)
- `tidal_flood_hazard` — Tidal shoreline hazard (teal)

**Compare:** Where does the DOEE 100-year model extend beyond the FEMA floodplain?
These areas represent urban flooding risk not captured in regulatory mapping.

---

## Recommended Reading

- [DC DOEE Flood Risk Information](https://doee.dc.gov/service/flood-risk-district)
- [FEMA National Flood Hazard Layer](https://www.fema.gov/flood-maps/national-flood-hazard-layer)
- [USGS StreamStats — DC Stormwater Application](https://streamstats.usgs.gov)
- [DC Water Clean Rivers Project](https://www.dcwater.com/cleanrivers)
