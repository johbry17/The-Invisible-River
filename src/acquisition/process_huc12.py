"""
acquisition/process_huc12.py
----------------------------
Extract DC-relevant HUC-12 boundaries from the USGS WBD Region 02 GeoPackage
and save a scoped processed layer.

The regional GPKG (data/raw/hydrology/WBD_02_HU2_GPKG/WBD_02_HU2_GPKG.gpkg)
is preserved unchanged. This script produces:
  data/processed/huc12_dc.gpkg

Selection criteria
------------------
Primary: HUC-12 units that contain DC territory (states field includes "DC")
         → 6 units, matching the coverage of the USGS StreamStats DEM release.
Context: HUC-12 units that intersect the DC bounding box but are entirely
         outside DC (MD/VA) — included as regional drainage context.

The two sets are stored as separate layers so they can be distinguished.

Run from project root:
    python -m src.acquisition.process_huc12
"""

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import shapely.geometry as sg

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import DC_CRS, WGS84, reproject, validate_and_fix

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

GPKG_RAW = ROOT / "data" / "raw" / "hydrology" / "WBD_02_HU2_GPKG" / "WBD_02_HU2_GPKG.gpkg"
OUT_GPKG = ROOT / "data" / "processed" / "huc12_dc.gpkg"
META_PATH = ROOT / "data" / "metadata" / "acquisition_log.json"


def load_and_process() -> None:
    if not GPKG_RAW.exists():
        raise FileNotFoundError(f"WBD GPKG not found: {GPKG_RAW}")

    logger.info("Loading WBDHU12 from regional GeoPackage (%s)...", GPKG_RAW.name)
    huc12 = gpd.read_file(str(GPKG_RAW), layer="WBDHU12")
    logger.info("Region 02 HUC-12 total: %d features, CRS=%s", len(huc12), huc12.crs)

    # -- primary selection: DC-territory units (states contains "DC") --
    dc_primary = huc12[huc12["states"].str.contains("DC", na=False)].copy()
    logger.info("Primary (DC territory):  %d units", len(dc_primary))
    for _, r in dc_primary.iterrows():
        logger.info("  %s  %-45s  %.2f km²  %s",
                    r["huc12"], r["name"], r["areasqkm"], r["states"])

    # -- context selection: bbox intersection minus primary --
    dc_bbox = sg.box(-77.12, 38.79, -76.91, 38.99)
    huc12_wgs = huc12.to_crs(WGS84)
    dc_bbox_gdf = gpd.GeoDataFrame(geometry=[dc_bbox], crs=WGS84)
    bbox_hits = gpd.sjoin(huc12_wgs, dc_bbox_gdf, how="inner", predicate="intersects")
    primary_hucs = set(dc_primary["huc12"])
    dc_context = bbox_hits[~bbox_hits["huc12"].isin(primary_hucs)].copy()
    logger.info("Context (adjacent, bbox): %d units", len(dc_context))
    for _, r in dc_context.iterrows():
        logger.info("  %s  %-45s  %.2f km²  %s",
                    r["huc12"], r["name"], r["areasqkm"], r["states"])

    # -- validate and reproject both --
    for label, gdf in [("primary", dc_primary), ("context", dc_context)]:
        gdf = validate_and_fix(gdf, label=f"huc12_{label}")
        gdf = reproject(gdf, DC_CRS, source_label=f"huc12_{label}")
        gdf["geom_area_km2"] = gdf.geometry.area / 1e6

        OUT_GPKG.parent.mkdir(parents=True, exist_ok=True)
        gdf.to_file(str(OUT_GPKG), layer=f"huc12_{label}", driver="GPKG")
        logger.info("Saved layer huc12_%s to %s (%d features)", label, OUT_GPKG.name, len(gdf))

    # -- update acquisition log --
    _log_manual_download(
        name="USGS WBD Region 02 HUC-12 (processed, DC scope)",
        source="USGS WBD Region 02 GeoPackage (manual download)",
        local_path=str(OUT_GPKG),
        feature_count_primary=len(dc_primary),
        feature_count_context=len(dc_context),
    )


def _log_manual_download(**kwargs) -> None:
    if META_PATH.exists():
        with open(META_PATH, "r", encoding="utf-8") as f:
            log = json.load(f)
    else:
        log = []

    log.append({
        "name": kwargs["name"],
        "source": kwargs["source"],
        "local_path": kwargs["local_path"],
        "feature_count_primary": kwargs.get("feature_count_primary"),
        "feature_count_context": kwargs.get("feature_count_context"),
        "crs": DC_CRS,
        "acquired_at": datetime.now(timezone.utc).isoformat(),
        "status": "processed",
        "notes": "Extracted from regional GPKG; original preserved at data/raw/hydrology/WBD_02_HU2_GPKG/",
    })

    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(log, f, indent=2)


def run():
    logger.info("=" * 60)
    logger.info("HUC-12 Processing")
    logger.info("=" * 60)
    load_and_process()
    logger.info("HUC-12 processing complete.")


if __name__ == "__main__":
    run()
