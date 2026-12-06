"""
acquisition/remaining_layers.py
--------------------------------
Downloads layers that were not completed by dc_gis_layers.py:
  - Flood layers (flood model 1yr / 100yr / tidal / storm surge / CRS)
  - Tree canopy summary layers
  - Soil type
  - USGS WBD HUC-8 / HUC-10 / HUC-12 (DC region, bbox-filtered)
  - USGS NHDPlus HR flowlines, waterbodies, catchments (DC region)

Run with: python -m src.acquisition.remaining_layers
"""

import json
import logging
import sys
import time
from pathlib import Path

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
META = Path(__file__).resolve().parents[2] / "data" / "metadata"
META.mkdir(parents=True, exist_ok=True)

DCGIS = "https://maps2.dcgis.dc.gov/dcgis/rest/services"
WBD   = "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer"
NHD   = "https://hydro.nationalmap.gov/arcgis/rest/services/NHDPlus_HR/MapServer"

# DC area bounding box in Web Mercator (EPSG:3857 / wkid 102100)
DC_BBOX_WM = "-8590000,4698000,-8555000,4731000"

# ---------------------------------------------------------------------------
# Layer registry — (base_url, layer_id, theme, stem, description, use_bbox)
# ---------------------------------------------------------------------------
LAYERS = [
    # Flood layers (small feature counts)
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 1,
     "flood", "floodplains_2023", "Floodplains 2023", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 82,
     "flood", "floodplains_2020", "Floodplains 2020", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 11,
     "flood", "flood_model_1yr", "Integrated Flood Model 1yr", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 12,
     "flood", "flood_model_100yr", "Integrated Flood Model 100yr", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 2,
     "flood", "tidal_flood_hazard", "Tidal Flood Hazard", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 36,
     "flood", "hurricane_storm_surge", "Hurricane Storm Surge", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 39,
     "flood", "crs_sfha", "CRS Special Flood Hazard Areas", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Flood_WebMercator/MapServer", 73,
     "flood", "floodplains_2016", "Floodplains 2016", False),
    # Soil
    (f"{DCGIS}/DCGIS_DATA/Environment_Land_WebMercator/MapServer", 17,
     "hydrology", "soil_type", "Soil Type", False),
    (f"{DCGIS}/DCGIS_DATA/Environment_Land_WebMercator/MapServer", 18,
     "hydrology", "soil_type_slope", "Soil Type by Slope", False),
    # Tree canopy summary (pre-aggregated by geography)
    (f"{DCGIS}/DCGIS_DATA/Urban_Tree_Canopy/MapServer", 10,
     "canopy", "tree_canopy_ward_2020", "Tree Canopy by Ward 2020", False),
    (f"{DCGIS}/DCGIS_DATA/Urban_Tree_Canopy/MapServer", 0,
     "canopy", "tree_canopy_anc_2020", "Tree Canopy by ANC 2020", False),
    (f"{DCGIS}/DCGIS_DATA/Urban_Tree_Canopy/MapServer", 4,
     "canopy", "tree_canopy_dc_2020", "Tree Canopy by DC 2020", False),
    (f"{DCGIS}/DCGIS_DATA/Urban_Tree_Canopy/MapServer", 22,
     "canopy", "tree_canopy_ward_2015", "Tree Canopy by Ward 2015", False),
    (f"{DCGIS}/DCGIS_DATA/Urban_Tree_Canopy/MapServer", 56,
     "canopy", "tree_canopy_anc_2015", "Tree Canopy by ANC 2015", False),
    # USGS WBD (HUC boundaries — bbox-filtered to DC region)
    (WBD, 4, "hydrology", "huc8_dc_region",  "USGS WBD HUC-8 (DC region)",  True),
    (WBD, 5, "hydrology", "huc10_dc_region", "USGS WBD HUC-10 (DC region)", True),
    (WBD, 6, "hydrology", "huc12_dc_region", "USGS WBD HUC-12 (DC region)", True),
    # USGS NHDPlus HR (bbox-filtered to DC region)
    (NHD, 3, "hydrology", "nhd_flowlines_dc",  "NHDPlus HR Flowlines (DC)",  True),
    (NHD, 9, "hydrology", "nhd_waterbodies_dc","NHDPlus HR Waterbodies (DC)", True),
]


def _query_layer(base_url, layer_id, *, use_bbox=False, batch=2000, timeout=90):
    url = f"{base_url}/{layer_id}/query"
    params = {
        "outFields": "*",
        "outSR": 4326,
        "f": "geojson",
        "resultRecordCount": batch,
        "returnGeometry": True,
    }
    if use_bbox:
        params["geometry"] = DC_BBOX_WM
        params["geometryType"] = "esriGeometryEnvelope"
        params["inSR"] = 102100
        params["spatialRel"] = "esriSpatialRelIntersects"
    else:
        params["where"] = "1=1"

    all_features = []
    offset = 0
    headers = {"User-Agent": "invisible-river-research/1.0"}

    while True:
        params["resultOffset"] = offset
        resp = requests.get(url, params=params, timeout=timeout, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        if "error" in data:
            raise RuntimeError(f"Service error: {data['error']}")
        features = data.get("features", [])
        all_features.extend(features)
        logger.debug("  offset=%d  fetched=%d  total=%d", offset, len(features), len(all_features))
        if len(features) < batch:
            break
        offset += batch
        time.sleep(0.3)

    return {"type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
            "features": all_features}


def _record(meta_path, record):
    if meta_path.exists():
        with open(meta_path) as f:
            log = json.load(f)
    else:
        log = []
    log.append(record)
    with open(meta_path, "w") as f:
        json.dump(log, f, indent=2)


def download_layer(base_url, layer_id, theme, stem, description, use_bbox):
    dest = RAW / theme / f"{stem}.geojson"
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists() and dest.stat().st_size > 200:
        logger.info("  SKIP (exists): %s", stem)
        return dest

    logger.info("Downloading: %s  [layer %d, bbox=%s]", description, layer_id, use_bbox)
    try:
        geojson = _query_layer(base_url, layer_id, use_bbox=use_bbox)
        n = len(geojson["features"])
        with open(dest, "w", encoding="utf-8") as f:
            json.dump(geojson, f)
        size_mb = dest.stat().st_size / 1e6
        logger.info("  OK  %d features  %.2f MB  → %s", n, size_mb, dest.name)
        _record(META / "acquisition_log.json", {
            "name": description, "layer_id": layer_id,
            "local_path": str(dest), "feature_count": n,
            "file_size_mb": round(size_mb, 3), "crs": "EPSG:4326",
            "acquired_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
            "status": "downloaded",
        })
    except Exception as exc:
        logger.error("  FAILED: %s — %s", description, exc)
        _record(META / "acquisition_log.json", {
            "name": description, "layer_id": layer_id,
            "local_path": str(dest), "error": str(exc),
            "acquired_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
            "status": "failed",
        })
    return dest


def main():
    logger.info("=" * 60)
    logger.info("Remaining Layer Acquisition — %d layers", len(LAYERS))
    logger.info("=" * 60)
    for base_url, layer_id, theme, stem, description, use_bbox in LAYERS:
        download_layer(base_url, layer_id, theme, stem, description, use_bbox)
    logger.info("Done.")


if __name__ == "__main__":
    main()
