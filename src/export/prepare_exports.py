"""
export/prepare_exports.py
--------------------------
Prepare standardised export files for QGIS and future Leaflet use.

Outputs:
  data/exports/vector/invisible_river_basemaps.gpkg   — boundaries, watersheds, hydrology
  data/exports/vector/invisible_river_stormwater.gpkg — sewer, infrastructure, BMP
  data/exports/vector/invisible_river_flood.gpkg      — flood hazard layers
  data/exports/tables/dc_summary_stats.csv            — key headline statistics
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import DC_CRS, WGS84, reproject, to_wgs84, save_gpkg

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

PROCESSED = ROOT / "data" / "processed"
EXPORTS_V = ROOT / "data" / "exports" / "vector"
EXPORTS_T = ROOT / "data" / "exports" / "tables"
for d in [EXPORTS_V, EXPORTS_T]:
    d.mkdir(parents=True, exist_ok=True)


def _load_layer(gpkg_path: Path, layer: str) -> gpd.GeoDataFrame | None:
    if not gpkg_path.exists():
        logger.warning("GPKG not found: %s", gpkg_path)
        return None
    try:
        gdf = gpd.read_file(gpkg_path, layer=layer)
        logger.info("Loaded %s / %s: %d features", gpkg_path.name, layer, len(gdf))
        return gdf
    except Exception as exc:
        logger.warning("Could not load %s / %s: %s", gpkg_path.name, layer, exc)
        return None


def _simplify_for_web(gdf: gpd.GeoDataFrame, tolerance_m: float = 5.0) -> gpd.GeoDataFrame:
    """Simplify geometry for web export (tolerance in meters in DC_CRS)."""
    gdf_proj = reproject(gdf, DC_CRS)
    gdf_proj["geometry"] = gdf_proj.geometry.simplify(tolerance_m, preserve_topology=True)
    return to_wgs84(gdf_proj)


def build_basemaps_gpkg() -> None:
    """Package boundary and hydrology layers for QGIS."""
    out_path = EXPORTS_V / "invisible_river_basemaps.gpkg"
    specs = [
        (PROCESSED / "dc_boundary.gpkg",    "dc_boundary",      "dc_boundary"),
        (PROCESSED / "dc_watersheds.gpkg",  "watersheds",       "dc_watersheds"),
        (PROCESSED / "dc_subwatersheds.gpkg","subwatersheds",   "dc_subwatersheds"),
        (PROCESSED / "huc_boundaries.gpkg", "huc10",            "huc10"),
        (PROCESSED / "huc_boundaries.gpkg", "huc8",             "huc8"),
        (PROCESSED / "hydrography.gpkg",    "streams",          "streams"),
        (PROCESSED / "hydrography.gpkg",    "waterbodies",      "waterbodies"),
        (PROCESSED / "hydrography.gpkg",    "nhd_flowlines",    "nhd_flowlines"),
    ]
    for gpkg, layer, out_layer in specs:
        gdf = _load_layer(gpkg, layer)
        if gdf is not None:
            save_gpkg(gdf, out_path, layer=out_layer)
    logger.info("Built basemaps GPKG: %s", out_path)


def build_stormwater_gpkg() -> None:
    """Package stormwater layers for QGIS."""
    out_path = EXPORTS_V / "invisible_river_stormwater.gpkg"
    infra_gpkg = PROCESSED / "stormwater_infrastructure.gpkg"

    layers_to_export = [
        "css_area", "css_sewershed", "ms4_area", "ms4_sewershed",
        "ms4_outfalls", "storm_drains_doee", "doee_bmp",
    ]
    for layer in layers_to_export:
        gdf = _load_layer(infra_gpkg, layer)
        if gdf is not None:
            save_gpkg(gdf, out_path, layer=layer)
    logger.info("Built stormwater GPKG: %s", out_path)


def build_flood_gpkg() -> None:
    """Package flood hazard layers for QGIS."""
    out_path = EXPORTS_V / "invisible_river_flood.gpkg"
    flood_gpkg = PROCESSED / "flood_hazard.gpkg"

    layers_to_export = [
        "floodplains_2023", "floodplains_2016",
        "flood_model_100yr", "flood_model_1yr",
        "tidal_flood_hazard", "hurricane_storm_surge", "crs_sfha",
    ]
    for layer in layers_to_export:
        gdf = _load_layer(flood_gpkg, layer)
        if gdf is not None:
            save_gpkg(gdf, out_path, layer=layer)
    logger.info("Built flood GPKG: %s", out_path)


def build_summary_stats() -> None:
    """Compile headline statistics from analysis outputs."""
    tables = ROOT / "outputs" / "tables"
    rows = []

    # From impervious analysis
    imp_csv = tables / "impervious_by_watershed.csv"
    if imp_csv.exists():
        df = pd.read_csv(imp_csv)
        dc_row = df[df["level"] == "DC"]
        if not dc_row.empty:
            rows.append({
                "metric": "DC impervious surface area (km²)",
                "value": float(dc_row["impervious_km2"].iloc[0]),
                "source": "DOEE Impervious Surface 2025 / DC GIS",
            })
            rows.append({
                "metric": "DC impervious percentage (%)",
                "value": float(dc_row["impervious_pct"].iloc[0]),
                "source": "DOEE Impervious Surface 2025 / DC GIS",
            })
        ws_rows = df[df["level"] == "Major watershed"].sort_values("impervious_pct", ascending=False)
        for _, r in ws_rows.iterrows():
            rows.append({
                "metric": f"Impervious % — {r['unit']}",
                "value": float(r["impervious_pct"]),
                "source": "DOEE Impervious Surface 2025 / DC GIS",
            })

    # From watershed analysis
    ws_csv = tables / "watershed_summary.csv"
    if ws_csv.exists():
        df = pd.read_csv(ws_csv)
        major = df[df["level"] == "Major watershed"]
        rows.append({"metric": "Number of major watersheds", "value": len(major),
                     "source": "DOEE DC Watersheds"})
        rows.append({"metric": "Number of TMDL subwatersheds", "value": len(df[df["level"] == "TMDL analysis unit"]),
                     "source": "DOEE DC Subwatersheds"})

    # From infrastructure
    infra_csv = tables / "infrastructure_summary.csv"
    if infra_csv.exists():
        df = pd.read_csv(infra_csv)
        for _, r in df.iterrows():
            rows.append({
                "metric": f"Features — {r['layer']}",
                "value": int(r["features"]),
                "source": "DC GIS / DOEE",
            })

    df_out = pd.DataFrame(rows)
    out_path = EXPORTS_T / "dc_summary_stats.csv"
    df_out.to_csv(out_path, index=False)
    logger.info("Summary stats: %d rows → %s", len(df_out), out_path)


def run():
    logger.info("=" * 60)
    logger.info("Building Export Packages")
    logger.info("=" * 60)
    build_basemaps_gpkg()
    build_stormwater_gpkg()
    build_flood_gpkg()
    build_summary_stats()
    logger.info("Exports complete.")


if __name__ == "__main__":
    run()
