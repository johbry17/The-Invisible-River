"""
acquisition/dc_gis_layers.py
----------------------------
Master acquisition script for DC GIS ArcGIS MapServer layers.

Run with: python -m src.acquisition.dc_gis_layers

All layers are queried via the ArcGIS REST /query endpoint with
GeoJSON output and stored in data/raw/<theme>/ as GeoJSON files.
Acquisition is logged to data/metadata/acquisition_log.json.

The script is idempotent: skip_if_exists=True means re-running adds only
missing files and does not re-download existing data.
"""

import json
import logging
import sys
import time
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Setup logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
META = Path(__file__).resolve().parents[2] / "data" / "metadata"
META.mkdir(parents=True, exist_ok=True)

BASE = "https://maps2.dcgis.dc.gov/dcgis/rest/services"

# ---------------------------------------------------------------------------
# Layer registry
# Each entry: (service_path, layer_id, theme_subdir, file_stem, description)
# ---------------------------------------------------------------------------
LAYERS = [
    # -- Boundaries --
    ("DCGIS_DATA/Administrative_Other_Boundaries_WebMercator/MapServer", 10,
     "boundaries", "dc_boundary", "DC Municipal Boundary"),
    ("DCGIS_DATA/Administrative_Other_Boundaries_WebMercator/MapServer", 17,
     "boundaries", "neighborhood_clusters", "Neighborhood Clusters"),
    ("DCGIS_DATA/Administrative_Other_Boundaries_WebMercator/MapServer", 11,
     "boundaries", "dc_quadrants", "DC Quadrants"),

    # -- Hydrology & Water --
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 44,
     "hydrology", "dc_watersheds", "DC Watersheds"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 67,
     "hydrology", "dc_subwatersheds", "DC Subwatersheds"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 26,
     "hydrology", "watersheds_alt", "Watersheds (alt layer)"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 20,
     "hydrology", "subwatersheds_alt", "Subwatersheds (alt layer)"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 13,
     "hydrology", "hydrography", "Hydrography (streams)"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 14,
     "hydrology", "hydrography_centerline", "Hydrography Centerline"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 24,
     "hydrology", "waterbodies", "Waterbodies"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 27,
     "hydrology", "wetland_types", "Wetland Types"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 28,
     "hydrology", "wetland_types_general", "Wetland Types (General)"),
    ("DCGIS_DATA/Environment_Water_WebMercator/MapServer", 33,
     "hydrology", "chesapeake_bay_watersheds", "Chesapeake Bay Watersheds"),

    # -- Stormwater & Sewer --
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 0,
     "stormwater", "ms4_area", "MS4 (Municipal Separate Storm Sewer System) Area"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 30,
     "stormwater", "ms4_sewershed", "MS4 Sewershed"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 31,
     "stormwater", "css_area", "Combined Sewer System (CSS) Area"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 19,
     "stormwater", "css_sewershed", "CSS Sewershed"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 68,
     "stormwater", "ms4_outfalls", "MS4 Outfalls"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 47,
     "stormwater", "storm_drains_doee", "Storm Drains (DOEE)"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 42,
     "stormwater", "doee_bmp", "DOEE Best Management Practices (Green Infrastructure)"),

    # -- Impervious Surfaces --
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 74,
     "impervious", "impervious_2025", "Impervious Surface 2025"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 73,
     "impervious", "impervious_2023", "Impervious Surface 2023"),
    ("DCGIS_DATA/Environment_Stormwater_Management_WebMercator/MapServer", 72,
     "impervious", "impervious_2021", "Impervious Surface 2021"),

    # -- Flood --
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 1,
     "flood", "floodplains_2023", "Floodplains 2023 (FEMA NFHL)"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 82,
     "flood", "floodplains_2020", "Floodplains 2020"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 11,
     "flood", "flood_model_1yr", "Integrated Flood Model 1-Year Scenario"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 12,
     "flood", "flood_model_100yr", "Integrated Flood Model 100-Year Scenario"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 2,
     "flood", "tidal_flood_hazard", "Tidal Shoreline Flood Hazard Area"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 36,
     "flood", "hurricane_storm_surge", "Hurricane Storm Surge"),
    ("DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 39,
     "flood", "crs_sfha", "CRS Special Flood Hazard Areas"),

    # -- Soils --
    ("DCGIS_DATA/Environment_Land_WebMercator/MapServer", 17,
     "hydrology", "soil_type", "Soil Type"),
    ("DCGIS_DATA/Environment_Land_WebMercator/MapServer", 18,
     "hydrology", "soil_type_slope", "Soil Type by Slope"),

    # -- Tree canopy (summary layers, not raw raster) --
    ("DCGIS_DATA/Urban_Tree_Canopy/MapServer", 10,
     "canopy", "tree_canopy_ward_2020", "Urban Tree Canopy by Ward 2020"),
    ("DCGIS_DATA/Urban_Tree_Canopy/MapServer", 0,
     "canopy", "tree_canopy_anc_2020", "Urban Tree Canopy by ANC 2020"),
    ("DCGIS_DATA/Urban_Tree_Canopy/MapServer", 4,
     "canopy", "tree_canopy_dc_2020", "Urban Tree Canopy by DC Boundary 2020"),
]


# ---------------------------------------------------------------------------
# Download helpers
# ---------------------------------------------------------------------------

def _query_layer(
    service_path: str,
    layer_id: int,
    *,
    out_sr: int = 4326,
    batch: int = 2000,
    timeout: int = 60,
) -> dict:
    """Paginate through an ArcGIS layer and return all features as GeoJSON."""
    url = f"{BASE}/{service_path}/{layer_id}/query"
    params = {
        "where": "1=1",
        "outFields": "*",
        "outSR": out_sr,
        "f": "geojson",
        "resultRecordCount": batch,
        "returnGeometry": True,
    }
    all_features = []
    offset = 0
    headers = {"User-Agent": "invisible-river-research/1.0"}

    while True:
        params["resultOffset"] = offset
        resp = requests.get(url, params=params, timeout=timeout, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        features = data.get("features", [])
        all_features.extend(features)
        logger.debug("  offset=%d  fetched=%d  total=%d", offset, len(features), len(all_features))
        if len(features) < batch:
            break
        offset += batch
        time.sleep(0.25)

    crs_prop = {"type": "name", "properties": {"name": f"EPSG:{out_sr}"}}
    return {"type": "FeatureCollection", "crs": crs_prop, "features": all_features}


def _record_acquisition(log_path: Path, record: dict) -> None:
    if log_path.exists():
        with open(log_path, "r", encoding="utf-8") as f:
            log = json.load(f)
    else:
        log = []
    log.append(record)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)


def download_layer(
    service_path: str,
    layer_id: int,
    theme: str,
    stem: str,
    description: str,
    *,
    skip_if_exists: bool = True,
) -> Path:
    dest = RAW / theme / f"{stem}.geojson"
    dest.parent.mkdir(parents=True, exist_ok=True)

    if skip_if_exists and dest.exists():
        logger.info("  SKIP (exists): %s", dest.name)
        return dest

    logger.info("Downloading: %s  [layer %d]", description, layer_id)
    try:
        geojson = _query_layer(service_path, layer_id)
        n = len(geojson["features"])
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(geojson, f)
        size_mb = dest.stat().st_size / 1e6
        logger.info("  OK  %d features  %.2f MB  → %s", n, size_mb, dest.name)

        _record_acquisition(
            META / "acquisition_log.json",
            {
                "name": description,
                "service": service_path,
                "layer_id": layer_id,
                "local_path": str(dest),
                "feature_count": n,
                "file_size_mb": round(size_mb, 3),
                "crs": "EPSG:4326",
                "acquired_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
                "status": "downloaded",
            },
        )
        return dest

    except Exception as exc:
        logger.error("  FAILED: %s — %s", description, exc)
        _record_acquisition(
            META / "acquisition_log.json",
            {
                "name": description,
                "service": service_path,
                "layer_id": layer_id,
                "local_path": str(dest),
                "error": str(exc),
                "acquired_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
                "status": "failed",
            },
        )
        return dest


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    logger.info("=" * 60)
    logger.info("DC GIS Layer Acquisition — %d layers", len(LAYERS))
    logger.info("=" * 60)

    successes, failures, skips = 0, 0, 0
    for service_path, layer_id, theme, stem, description in LAYERS:
        dest = RAW / theme / f"{stem}.geojson"
        if dest.exists():
            logger.info("  SKIP (exists): %s", stem)
            skips += 1
            continue
        result = download_layer(service_path, layer_id, theme, stem, description)
        if result.exists() and result.stat().st_size > 100:
            successes += 1
        else:
            failures += 1

    logger.info("")
    logger.info("Done.  success=%d  failed=%d  skipped=%d", successes, failures, skips)


if __name__ == "__main__":
    main()
