"""Build all project Jupyter notebooks using nbformat."""
import nbformat as nbf
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NB_DIR = ROOT / "notebooks"
NB_DIR.mkdir(exist_ok=True)

def nb(title: str) -> nbf.NotebookNode:
    n = nbf.v4.new_notebook()
    n.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    return n

def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text)

def code(src: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(src)

def save(notebook: nbf.NotebookNode, filename: str) -> None:
    p = NB_DIR / filename
    with open(p, "w", encoding="utf-8") as f:
        nbf.write(notebook, f)
    print(f"  Created: {p}")

# ============================================================
# 01 — Environment and Data Inventory
# ============================================================
n = nb("01 — Environment & Data Inventory")
n.cells = [
md("""# 01 — Environment & Data Inventory
## The Invisible River: DC's Hidden Hydrology
**Purpose:** Verify the Python environment, list installed geospatial packages,
and audit the data catalog — summarising what has been acquired, what is accessible
via live services, and what remains unavailable.
"""),
code("""import sys, platform
from pathlib import Path

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
print(f"Python {sys.version}")
print(f"Platform: {platform.platform()}")
print(f"Project root: {ROOT}")
"""),
code("""# Package inventory
pkgs = [
    "geopandas", "rasterio", "fiona", "shapely", "pyproj", "pyogrio",
    "rasterstats", "pandas", "numpy", "matplotlib", "seaborn",
    "folium", "contextily", "requests", "tqdm",
]
max_len = max(len(p) for p in pkgs)
for p in pkgs:
    try:
        mod = __import__(p)
        v = getattr(mod, "__version__", "installed")
        print(f"  {p:<{max_len}}  {v}")
    except ImportError:
        print(f"  {p:<{max_len}}  NOT INSTALLED")
"""),
md("""## Data Inventory

The table below summarises all datasets considered for this project.
Status codes:
- **1** Downloaded and validated
- **2** Downloaded but not fully validated  
- **3** Accessible through a live service
- **4** Identified but not acquired
- **5** Unavailable or restricted
"""),
code("""import pandas as pd
from pathlib import Path

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()

# Build inventory from raw files on disk
raw = ROOT / "data" / "raw"
rows = []
for f in sorted(raw.rglob("*")):
    if f.is_file() and f.suffix in (".geojson", ".tif", ".gpkg", ".zip"):
        rows.append({
            "theme": f.parent.name,
            "file": f.name,
            "size_mb": round(f.stat().st_size / 1e6, 1),
            "status": 1 if f.suffix != ".zip" else 2,
        })

df = pd.DataFrame(rows)
df_summary = df.groupby("theme").agg(
    files=("file", "count"),
    total_mb=("size_mb", "sum")
).reset_index()

print(f"Total raw data files: {len(df)}")
print(f"Total raw data size: {df['size_mb'].sum():.0f} MB")
print()
print(df_summary.to_string(index=False))
"""),
code("""# Show full file listing
print(df.to_string(index=False))
"""),
md("""## Acquisition Log

Review what was downloaded and when.
"""),
code("""import json

log_path = ROOT / "data" / "metadata" / "acquisition_log.json"
if log_path.exists():
    with open(log_path) as f:
        log = json.load(f)
    df_log = pd.DataFrame(log)
    print(f"Acquisition log: {len(df_log)} entries")
    if "status" in df_log.columns:
        print(df_log.groupby("status")["name"].count())
    print()
    print(df_log[["name", "feature_count", "file_size_mb", "status", "acquired_at"]].to_string(index=False))
else:
    print("No acquisition log found.")
"""),
md("""## Key Data Sources

| Theme | Primary Source | Key Layers |
|---|---|---|
| Watersheds | DOEE / DC GIS | DC Watersheds, DC Subwatersheds |
| Hydrology | DOEE / USGS NHDPlus HR | Hydrography, Waterbodies, NHD Flowlines |
| HUC Boundaries | USGS WBD | HUC-8, HUC-10 (DC region) |
| Impervious Surfaces | DOEE / DC GIS | 2025, 2023, 2021 editions |
| Stormwater Infrastructure | DOEE / DC GIS | MS4 area/outfalls, CSS area/sewershed, storm drains |
| Green Infrastructure | DOEE / DC GIS | DOEE BMP (58,226 features) |
| Flood Hazard | DOEE / DC GIS / FEMA | FEMA NFHL, Integrated Flood Model (1yr, 100yr), Tidal |
| Tree Canopy | DC GIS Urban Tree Canopy | By ward and ANC, 2015 & 2020 |
| Terrain & Drainage | USGS StreamStats (DOI: 10.5066/P9AJLI3I) | 1-m LiDAR DEM, flow direction, flow accumulation |
| Soil | DC GIS | Soil type, soil type by slope |

### Key Gaps / Limitations

| Dataset | Status | Reason |
|---|---|---|
| HUC-12 subwatersheds | 4 — Not acquired | USGS WBD service returned 500 error for GeoJSON; HUC-10 and DOEE subwatersheds provide adequate DC coverage |
| Stormwater pipe network | 5 — Restricted | DC's stormwater pipe network is protected (USGS note in StreamStats release) |
| Historical buried waterways | 4 — Identified | No digitized DC-specific layer found; USGS hydrography provides partial historical context |
| 1-meter LiDAR DEM | 4 — Identified | 1.52 GB zip; too large for automated download in this session; documented for manual retrieval |
| CSO overflow records | 4 — Identified | DC Water does not publish structured GIS records; EPA ECHO provides some data |
"""),
]
save(n, "01_environment_and_data_inventory.ipynb")

# ============================================================
# 02 — Watersheds and Hydrology
# ============================================================
n = nb("02 — Watersheds and Hydrology")
n.cells = [
md("""# 02 — Watersheds and Hydrology

**Purpose:** Inspect and compare watershed boundary layers, characterise major drainage basins,
examine the hydrography network, and document key CRS and geographic decisions.

**Key datasets:**
- DOEE DC Watersheds (3 major basins)
- DOEE DC Subwatersheds (188 TMDL analysis units)
- USGS WBD HUC-8 and HUC-10
- DC Hydrography (1,097 stream segments)
- NHDPlus HR Flowlines (4,642 segments)
- Waterbodies (1,293 features)

**CRS decision:** All analysis uses EPSG:26985 (Maryland State Plane, metres).
Web exports use EPSG:4326 (WGS-84).
"""),
code("""import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT))

from src.processing.spatial import DC_CRS, WGS84

PROCESSED = ROOT / "data" / "processed"
MAPS = ROOT / "outputs" / "maps"
TABLES = ROOT / "outputs" / "tables"
"""),
code("""# Load watershed layers
watersheds = gpd.read_file(PROCESSED / "dc_watersheds.gpkg", layer="watersheds")
subwatersheds = gpd.read_file(PROCESSED / "dc_subwatersheds.gpkg", layer="subwatersheds")
dc_boundary = gpd.read_file(PROCESSED / "dc_boundary.gpkg", layer="dc_boundary")
huc10 = gpd.read_file(PROCESSED / "huc_boundaries.gpkg", layer="huc10")
streams = gpd.read_file(PROCESSED / "hydrography.gpkg", layer="streams")
waterbodies = gpd.read_file(PROCESSED / "hydrography.gpkg", layer="waterbodies")
nhd = gpd.read_file(PROCESSED / "hydrography.gpkg", layer="nhd_flowlines")

print("DC Boundary (EPSG):", dc_boundary.crs.to_epsg())
print(f"DC Watersheds: {len(watersheds)} basins")
print(f"DC Subwatersheds: {len(subwatersheds)} TMDL units")
print(f"USGS HUC-10: {len(huc10)} units")
print(f"Hydrography: {len(streams)} stream segments")
print(f"NHD Flowlines: {len(nhd)} segments")
print(f"Waterbodies: {len(waterbodies)} features")
"""),
code("""# Watershed summary table
ws_summary = pd.read_csv(TABLES / "watershed_summary.csv")
print("DOEE Major Watersheds:")
print(ws_summary[ws_summary["level"] == "Major watershed"].to_string(index=False))
print()
print("USGS HUC-10 (DC region):")
print(ws_summary[ws_summary["level"] == "USGS Watershed"].to_string(index=False))
"""),
code("""# Subwatershed statistics
sub_areas = subwatersheds["area_km2"]
print("Subwatershed area statistics:")
print(f"  Count:  {len(sub_areas)}")
print(f"  Min:    {sub_areas.min():.4f} km²")
print(f"  Max:    {sub_areas.max():.4f} km²")
print(f"  Median: {sub_areas.median():.4f} km²")
print(f"  Total:  {sub_areas.sum():.2f} km²")
"""),
code("""# Inspect watershed attribute fields
name_col = next((c for c in watersheds.columns if 'WSHED' in c.upper() or c.upper() == 'NAME'), None)
print("Watershed columns:", list(watersheds.columns))
print(f"Name column: {name_col}")
print()
print(watersheds[[c for c in watersheds.columns if c != 'geometry']].to_string())
"""),
code("""# Display watershed map (pre-generated)
from IPython.display import Image
img_path = MAPS / "01_watersheds.png"
if img_path.exists():
    display(Image(str(img_path), width=900))
else:
    print("Map not yet generated — run src/analysis/watershed_analysis.py")
"""),
code("""# Inspect DC subwatershed columns
print("Subwatershed columns:", list(subwatersheds.columns))
print()
# Find name column
sub_name = next((c for c in subwatersheds.columns if 'NAME' in c.upper() or 'SUBSHED' in c.upper()), None)
if sub_name:
    print(f"Name column: {sub_name}")
    print(subwatersheds[[sub_name, 'area_km2']].sort_values('area_km2', ascending=False).head(20).to_string())
"""),
code("""# NHD Flowline attribute inspection
print("NHD Flowline columns:", list(nhd.columns)[:15])
if 'ftype' in nhd.columns:
    print("\\nFlowline types (ftype):")
    print(nhd['ftype'].value_counts().to_string())
if 'streamorde' in nhd.columns:
    print("\\nStream order distribution:")
    print(nhd['streamorde'].value_counts().sort_index().to_string())
"""),
md("""## Geographic Coverage Assessment

**DC Watersheds (DOEE)**
- Three major basins: Rock Creek, Anacostia River, and Potomac River direct drainage
- Watershed boundaries follow the USGS HUC-10 framework but are clipped to DC jurisdiction
- Some areas drain directly to the Potomac without routing through Rock Creek or Anacostia

**Subwatersheds (DOEE)**
- 188 TMDL analysis units
- Includes CSS (Combined Sewer), MS4, and direct-drain overland flow areas
- Fine-grained enough for neighbourhood-scale analysis

**Key geographic decision**
The DOEE DC Subwatersheds are the primary analytical unit for most analyses
because they reflect actual drainage management (combining surface flow and pipe
network), are publicly documented, and are used in TMDL compliance reporting.
USGS HUC-12 is not available as a download in this session but HUC-10 provides
regional context. The DOEE subwatersheds are more analytically appropriate for
DC-specific work.
"""),
]
save(n, "02_watersheds_and_hydrology.ipynb")

# ============================================================
# 03 — Impervious Surfaces
# ============================================================
n = nb("03 — Impervious Surfaces")
n.cells = [
md("""# 03 — Impervious Surfaces

**Purpose:** Inspect and analyse the DOEE impervious surface dataset (2025 edition),
calculate impervious cover by watershed, and compare across DC's drainage basins.

**Key finding:** Washington DC is 40.9% impervious (72.52 km² of 177.46 km²).

**Datasets:**
- Impervious Surface 2025 (249,250 features; 367 MB GeoJSON)
- Also present: 2023 and 2021 editions for temporal comparison

**Analytical approach:** Spatial intersection and area summation per watershed.
Area calculations use EPSG:26985 (Maryland State Plane, metres) — never geographic degrees.
"""),
code("""import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT))

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
"""),
code("""# Load impervious summary (pre-computed)
imp_csv = TABLES / "impervious_by_watershed.csv"
df = pd.read_csv(imp_csv)

# DC-wide total
dc_row = df[df["level"] == "DC"].iloc[0]
print(f"=== DC Impervious Surface 2025 ===")
print(f"  Total area:       {dc_row['total_area_km2']:.2f} km²")
print(f"  Impervious area:  {dc_row['impervious_km2']:.2f} km²")
print(f"  Impervious cover: {dc_row['impervious_pct']:.1f}%")
print()

# By major watershed
ws = df[df["level"] == "Major watershed"].sort_values("impervious_pct", ascending=False)
print("By major watershed:")
print(ws[["unit", "total_area_km2", "impervious_km2", "impervious_pct"]].to_string(index=False))
"""),
code("""# Subwatershed statistics
sub = df[df["level"] == "Subwatershed"]
print(f"Subwatershed imperviousness statistics ({len(sub)} units):")
print(f"  Minimum: {sub['impervious_pct'].min():.1f}%")
print(f"  Maximum: {sub['impervious_pct'].max():.1f}%")
print(f"  Median:  {sub['impervious_pct'].median():.1f}%")
print(f"  Mean:    {sub['impervious_pct'].mean():.1f}%")
print()
print("Most impervious subwatersheds (top 10):")
print(sub.sort_values("impervious_pct", ascending=False).head(10)[
    ["unit", "total_area_km2", "impervious_km2", "impervious_pct"]
].to_string(index=False))
print()
print("Least impervious subwatersheds (bottom 10):")
print(sub.sort_values("impervious_pct").head(10)[
    ["unit", "total_area_km2", "impervious_km2", "impervious_pct"]
].to_string(index=False))
"""),
code("""# Distribution histogram
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

sub["impervious_pct"].hist(bins=20, ax=axes[0], color="#d6604d", edgecolor="white")
axes[0].axvline(dc_row["impervious_pct"], color="#333", linestyle="--",
                label=f"DC average ({dc_row['impervious_pct']:.1f}%)")
axes[0].set_xlabel("Impervious Cover (%)")
axes[0].set_ylabel("Number of Subwatersheds")
axes[0].set_title("Distribution of Impervious Cover\\nby Subwatershed")
axes[0].legend()

# Bar chart by major watershed
ws_sorted = ws.sort_values("impervious_pct", ascending=True)
bars = axes[1].barh(ws_sorted["unit"], ws_sorted["impervious_pct"], color="#d6604d", alpha=0.85)
axes[1].axvline(dc_row["impervious_pct"], color="#333", linestyle="--",
                label=f"DC avg {dc_row['impervious_pct']:.1f}%")
for bar, (_, row) in zip(bars, ws_sorted.iterrows()):
    axes[1].text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                 f"{row['impervious_pct']:.1f}%", va="center", fontsize=9)
axes[1].set_xlabel("Impervious Cover (%)")
axes[1].set_title("Impervious Cover by Major Watershed")
axes[1].set_xlim(0, 65)
axes[1].legend()
axes[1].spines["top"].set_visible(False)
axes[1].spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig(MAPS / "03a_impervious_distribution.png", dpi=150, bbox_inches="tight")
plt.show()
"""),
code("""# Map
from IPython.display import Image
img_path = MAPS / "03_impervious_surfaces.png"
if img_path.exists():
    display(Image(str(img_path), width=900))
"""),
md("""## Analytical Notes

**40.9% impervious is high** but expected for a dense urban environment.
Washington DC's urban core has very limited pervious surfaces; the lower values
in some subwatersheds reflect areas with significant park space (Rock Creek Park,
the National Mall, etc.).

**Data vintage:** The 2025 dataset is the most recent edition. The 2021 and 2023
editions are also downloaded and available for temporal comparison, though minor
mapping updates rather than major land-cover change likely drive most differences
at the city scale.

**Validation note:** The total impervious area (72.52 km²) divided by DC's area
(177.46 km²) = 40.9%. This should be cross-checked against DOEE-published
impervious surface totals and NLCD urban imperviousness estimates.
DC's NLCD 2021 urban imperviousness would provide an independent reference.

**Limitation:** The 249,250 polygon dataset represents individual impervious surfaces
(rooftops, paved areas, etc.) at parcel scale. Spatial analysis is computationally
intensive. For regional analysis, an aggregated or rasterized version would be
more efficient and is recommended for the Leaflet atlas.
"""),
]
save(n, "03_impervious_surfaces.ipynb")

# ============================================================
# 05 — Stormwater and Sewer
# ============================================================
n = nb("05 — Stormwater & Sewer")
n.cells = [
md("""# 05 — Stormwater & Sewer Infrastructure

**Purpose:** Inspect the stormwater and sewer infrastructure layers,
characterise the Combined Sewer System (CSS) and MS4 (separate storm sewer)
areas, examine outfall and storm drain distributions, and summarise the
DOEE Best Management Practices (green infrastructure) inventory.

**Key context:** Washington DC has a split drainage system. The older urban
core is served by a Combined Sewer System (CSS) where stormwater and
sewage share pipes. The newer suburban areas are served by MS4
(Municipal Separate Storm Sewer System). DC Water's Clean Rivers Project
is constructing deep rock tunnels to reduce combined sewer overflows.
"""),
code("""import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT))

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
"""),
code("""# Load infrastructure summary
infra_csv = TABLES / "infrastructure_summary.csv"
df = pd.read_csv(infra_csv)
print("Infrastructure Layer Summary:")
print(df.to_string(index=False))
"""),
code("""# Load infrastructure layers
infra_gpkg = PROCESSED / "stormwater_infrastructure.gpkg"
layers = {}
for lname in ["css_area", "ms4_area", "css_sewershed", "ms4_sewershed",
              "ms4_outfalls", "storm_drains_doee", "doee_bmp"]:
    try:
        gdf = gpd.read_file(infra_gpkg, layer=lname)
        layers[lname] = gdf
        print(f"  {lname:30s} {len(gdf):6d} features  {gdf.geom_type.mode().iloc[0]}")
    except Exception as e:
        print(f"  {lname:30s} NOT FOUND: {e}")
"""),
code("""# CSS vs MS4 area comparison
css = layers.get("css_area")
ms4 = layers.get("ms4_area")
if css is not None and "area_km2" in css.columns:
    print(f"CSS area: {css['area_km2'].sum():.2f} km²")
if ms4 is not None and "area_km2" in ms4.columns:
    print(f"MS4 area: {ms4['area_km2'].sum():.2f} km²")
"""),
code("""# Green Infrastructure (DOEE BMP) analysis
bmp = layers.get("doee_bmp")
if bmp is not None:
    print(f"Total BMP features: {len(bmp)}")
    print(f"Columns: {list(bmp.columns)[:12]}")
    # Find type column
    type_col = next((c for c in bmp.columns if any(k in c.lower() for k in ["type", "bmp", "category"])), None)
    print(f"Type column: {type_col}")
    if type_col:
        type_counts = bmp[type_col].value_counts().reset_index()
        type_counts.columns = ["bmp_type", "count"]
        print()
        print("BMP Types:")
        print(type_counts.to_string(index=False))

bmp_csv = TABLES / "bmp_types.csv"
if bmp_csv.exists():
    df_bmp = pd.read_csv(bmp_csv)
    print("\\nBMP Summary (from analysis):")
    print(df_bmp.to_string(index=False))
"""),
code("""# Outfall attributes
outfalls = layers.get("ms4_outfalls")
if outfalls is not None:
    print(f"MS4 Outfalls: {len(outfalls)}")
    print(f"Columns: {list(outfalls.columns)}")
    for col in outfalls.columns:
        if col != "geometry":
            unique_vals = outfalls[col].dropna().unique()
            if len(unique_vals) < 20:
                print(f"  {col}: {unique_vals[:10]}")
"""),
code("""# Map
from IPython.display import Image
img_path = MAPS / "05_stormwater_infrastructure.png"
if img_path.exists():
    display(Image(str(img_path), width=900))
"""),
md("""## Key Findings

**Combined Sewer System:** The CSS covers the older, denser urban core of DC
(roughly the area east of Rock Creek and north of the Potomac). In heavy rain
events, stormwater overwhelm causes combined sewer overflows (CSOs) that discharge
untreated sewage directly to Rock Creek and the Anacostia River.

**MS4 Separate System:** The newer areas (largely in northwest and northeast DC)
have separate storm and sanitary sewers. Stormwater drains directly to waterways
without treatment.

**DOEE Best Management Practices:** 58,226 BMP features documented — a substantial
green infrastructure inventory. This includes retention/detention facilities,
bioretention cells, permeable pavement, green roofs, etc. This number reflects
all DOEE-tracked installations including private as well as public sites.

**Storm Drains:** 3,184 DOEE-documented storm drain features with point locations.
This represents a subset of the actual drainage infrastructure; the full pipe
network is not publicly available (confirmed by USGS StreamStats documentation).

**Data limitation:** Individual stormwater pipe alignments are not publicly
available for DC. The clean river tunnels and major infrastructure are described
in DC Water's Clean Rivers Project documentation but not as downloadable GIS data.
"""),
]
save(n, "05_stormwater_and_sewer.ipynb")

# ============================================================
# 07 — Flood Exposure
# ============================================================
n = nb("07 — Flood Exposure")
n.cells = [
md("""# 07 — Flood Exposure

**Purpose:** Examine flood hazard datasets, compare FEMA and DOEE classifications,
assess spatial coverage of flood hazard zones, and calculate watershed-level
flood exposure percentages.

**Key distinction:** This notebook describes **modelled hazard** (FEMA NFHL),
**modelled integrated urban flood scenarios** (DOEE), and **tidal/coastal hazard**.
It does not describe:
- Observed flood events (historical flood records not yet acquired)
- Flood damage (not in available datasets)
- Future flood risk under climate change (outside scope of this phase)
"""),
code("""import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT))

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
"""),
code("""# Load flood summary table
flood_csv = TABLES / "flood_by_watershed.csv"
if flood_csv.exists():
    df = pd.read_csv(flood_csv)
    print("Flood exposure by watershed:")
    print(df.pivot_table(
        index="watershed", columns="flood_layer",
        values="flood_pct", aggfunc="first"
    ).to_string())
else:
    print("Flood table not yet generated.")
"""),
code("""# Load and inspect flood layers
flood_gpkg = PROCESSED / "flood_hazard.gpkg"
flood_layers = {}
for lname in ["floodplains_2023", "flood_model_100yr", "flood_model_1yr",
              "tidal_flood_hazard", "hurricane_storm_surge", "crs_sfha"]:
    try:
        gdf = gpd.read_file(flood_gpkg, layer=lname)
        flood_layers[lname] = gdf
        area_km2 = gdf["area_km2"].sum() if "area_km2" in gdf.columns else 0
        print(f"  {lname:35s} {len(gdf):5d} features  {area_km2:7.2f} km²")
    except Exception as e:
        print(f"  {lname:35s} NOT LOADED: {e}")
"""),
code("""# Inspect FEMA floodplain zone categories
fp = flood_layers.get("floodplains_2023")
if fp is not None:
    print("FEMA Floodplain 2023 columns:", list(fp.columns)[:12])
    zone_col = next((c for c in fp.columns if "zone" in c.lower() or "fld_zone" in c.lower()), None)
    print(f"Zone column: {zone_col}")
    if zone_col:
        print("\\nFlood zone types:")
        print(fp[zone_col].value_counts().to_string())
    # Area totals
    print(f"\\nTotal FEMA 100-yr flood area: {fp['area_km2'].sum():.2f} km²")
"""),
code("""# DOEE integrated flood model comparison
fm100 = flood_layers.get("flood_model_100yr")
fm1   = flood_layers.get("flood_model_1yr")
if fm100 is not None:
    print(f"DOEE 100-yr flood model: {len(fm100)} features, {fm100['area_km2'].sum():.2f} km²")
    print(f"Columns: {list(fm100.columns)[:10]}")
if fm1 is not None:
    print(f"DOEE 1-yr flood model:   {len(fm1)} features, {fm1['area_km2'].sum():.2f} km²")
"""),
code("""# Map
from IPython.display import Image
img_path = MAPS / "07_flood_exposure.png"
if img_path.exists():
    display(Image(str(img_path), width=900))
"""),
md("""## Flood Dataset Assessment

**FEMA NFHL (2023):** Covers primarily riverine and coastal flooding.
In DC, this captures the Potomac and Anacostia River floodplains.
The mapped 100-year flood zone is a standard planning and regulatory boundary
but does not capture interior pluvial flooding from overwhelmed storm sewers —
the dominant flooding mode in much of urban DC.

**DOEE Integrated Flood Model (100-year & 1-year scenarios):**
More comprehensive than FEMA, incorporating both riverine and urban/interior flooding.
The 100-year scenario (8,618 features, ~102 km²) is significantly larger than the FEMA
mapping, reflecting DOEE's modelling of interior pluvial flood mechanisms.

**Tidal Shoreline Flood Hazard:** Covers the Potomac River and Anacostia River
tidal segments. The area is small (6 features, 25 km²) but represents a distinctive
coastal flood pathway separate from riverine flooding.

**Key limitation:** These datasets represent modelled hazard areas, not observed floods.
DC's most severe flooding complaints are often in areas not captured by FEMA mapping —
particularly in low-lying areas with poor drainage in the CSS service zone.
"""),
]
save(n, "07_flood_exposure.ipynb")

# ============================================================
# 08 — Integrated EDA
# ============================================================
n = nb("08 — Integrated EDA")
n.cells = [
md("""# 08 — Integrated Exploratory Data Analysis

**Purpose:** Cross-layer analysis — combining watershed, impervious surface,
tree canopy, flood hazard, and infrastructure data to identify geographic patterns
and assess feasibility of further analysis.
"""),
code("""import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT))

PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
RAW = ROOT / "data" / "raw"
"""),
code("""# Load all analysis tables
imp_df = pd.read_csv(TABLES / "impervious_by_watershed.csv")
ws_df = pd.read_csv(TABLES / "watershed_summary.csv")

# Headline stats
dc_imp = imp_df[imp_df["level"] == "DC"].iloc[0]
print("=== DC Headline Statistics ===")
print(f"  Total area:           {dc_imp['total_area_km2']:.2f} km²")
print(f"  Impervious area:      {dc_imp['impervious_km2']:.2f} km² ({dc_imp['impervious_pct']:.1f}%)")
print(f"  Pervious area:        {dc_imp['total_area_km2'] - dc_imp['impervious_km2']:.2f} km² ({100 - dc_imp['impervious_pct']:.1f}%)")
print()
print(f"  Major watersheds:     {len(ws_df[ws_df['level'] == 'Major watershed'])}")
print(f"  TMDL subwatersheds:   {len(ws_df[ws_df['level'] == 'TMDL analysis unit'])}")
"""),
code("""# Tree canopy vs imperviousness comparison
canopy_path = RAW / "canopy" / "tree_canopy_ward_2020.geojson"
canopy = gpd.read_file(canopy_path)
print("Tree Canopy by Ward 2020 — columns:", list(canopy.columns))
print(canopy.drop(columns="geometry").to_string())
"""),
code("""# Tree canopy DC total
dc_canopy_path = RAW / "canopy" / "tree_canopy_dc_2020.geojson"
dc_canopy = gpd.read_file(dc_canopy_path)
print("DC Total Tree Canopy 2020:")
print(dc_canopy.drop(columns="geometry").to_string())
"""),
code("""# Impervious vs canopy comparison (using available summary data)
# If tree canopy % is available in the layer attributes
canopy_pct_col = next((c for c in dc_canopy.columns
                       if "pct" in c.lower() or "percent" in c.lower() or "tc" in c.lower()
                       or "canopy" in c.lower()), None)
print(f"Canopy % column: {canopy_pct_col}")
if canopy_pct_col:
    canopy_pct = float(dc_canopy[canopy_pct_col].iloc[0])
    imp_pct = float(dc_imp["impervious_pct"])
    other_pct = 100 - canopy_pct - imp_pct
    print(f"\\nDC Land Cover Estimate (2020/2025):")
    print(f"  Impervious:    {imp_pct:.1f}%")
    print(f"  Tree Canopy:   {canopy_pct:.1f}%")
    print(f"  Other pervious:{other_pct:.1f}%")
"""),
code("""# Spatial overview map (combined layers)
dc_boundary = gpd.read_file(PROCESSED / "dc_boundary.gpkg", layer="dc_boundary")
watersheds = gpd.read_file(PROCESSED / "dc_watersheds.gpkg", layer="watersheds")
streams = gpd.read_file(PROCESSED / "hydrography.gpkg", layer="streams")
waterbodies = gpd.read_file(PROCESSED / "hydrography.gpkg", layer="waterbodies")

# Load stormwater
infra_gpkg = PROCESSED / "stormwater_infrastructure.gpkg"
try:
    css = gpd.read_file(infra_gpkg, layer="css_area")
    ms4 = gpd.read_file(infra_gpkg, layer="ms4_area")
    bmp = gpd.read_file(infra_gpkg, layer="doee_bmp")
    has_infra = True
except:
    has_infra = False

fig, ax = plt.subplots(figsize=(10, 10))
dc_boundary.plot(ax=ax, color="#f5f5f0", edgecolor="none", zorder=1)

if has_infra:
    css.plot(ax=ax, color="#f4a582", alpha=0.3, edgecolor="none", label="CSS area", zorder=2)
    ms4.plot(ax=ax, color="#92c5de", alpha=0.3, edgecolor="none", label="MS4 area", zorder=2)
    bmp.plot(ax=ax, color="#1a9850", markersize=1, alpha=0.4, label="Green infra (BMP)", zorder=4)

waterbodies.plot(ax=ax, color="#4393c3", edgecolor="none", alpha=0.7, zorder=3)
streams.plot(ax=ax, color="#2171b5", linewidth=0.6, zorder=4)
watersheds.plot(ax=ax, color="none", edgecolor="#222", linewidth=2, zorder=5)
dc_boundary.plot(ax=ax, color="none", edgecolor="#111", linewidth=2, zorder=6)

ax.legend(loc="upper left", fontsize=9)
ax.set_title("The Invisible River: Drainage Infrastructure Overview\\nWashington, DC",
             fontsize=12, fontweight="bold")
ax.set_axis_off()
plt.tight_layout()
out = MAPS / "08_integrated_overview.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
plt.show()
print(f"Saved: {out}")
"""),
md("""## Feasibility Assessment

### What works well
- DOEE impervious surface data (2025) is excellent: 249K features, well-attributed
- Watershed and subwatershed boundaries are clean and well-documented
- Stormwater infrastructure (CSS/MS4 sewersheds, outfalls, storm drains) is complete
- DOEE BMP inventory is comprehensive (58K features)
- FEMA + DOEE flood datasets complement each other well
- NHDPlus HR flowlines provide good regional hydrographic context
- USGS 1-m flow accumulation and flow direction rasters are very high quality

### What requires more work
- Impervious raster aggregation would be faster than polygon clipping for analysis
- HUC-12 download needed for USGS watershed context (service issue — need manual download)
- Historical buried waterways — no digitized layer found; requires research
- LiDAR DEM (1.52 GB) needs manual retrieval and processing

### Recommended next steps
1. Build Leaflet atlas with available vector layers
2. Acquire HUC-12 shapefile from USGS National Map download client
3. Research historical waterway datasets (DOEE historical maps, Library of Congress)
4. Acquire and process 1-m LiDAR DEM for QGIS hillshade/terrain visualization
5. Cross-reference BMP data with impervious surface to calculate retention coverage
"""),
]
save(n, "08_integrated_eda.ipynb")

print("All notebooks created.")
