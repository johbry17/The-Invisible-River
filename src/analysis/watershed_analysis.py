"""
analysis/watershed_analysis.py
-------------------------------
Watershed and subwatershed inspection, area calculation, and
comparison of DOEE, USGS WBD, and NHDPlus HR watershed layers.

Outputs:
  data/processed/dc_watersheds.gpkg
  data/processed/dc_subwatersheds.gpkg
  data/processed/huc12_dc.gpkg
  outputs/tables/watershed_summary.csv
  outputs/maps/01_watersheds.png
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np

# Add project root to path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import (
    DC_CRS, WGS84, reproject, validate_and_fix,
    calculate_area_km2, to_wgs84, save_gpkg,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXPORTS = ROOT / "data" / "exports" / "vector"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"

for d in [PROCESSED, EXPORTS, TABLES, MAPS]:
    d.mkdir(parents=True, exist_ok=True)


def load_dc_boundary() -> gpd.GeoDataFrame:
    """Load and project the DC boundary polygon."""
    path = RAW / "boundaries" / "dc_boundary.geojson"
    gdf = gpd.read_file(path)
    gdf = reproject(gdf, DC_CRS, source_label="dc_boundary")
    gdf = validate_and_fix(gdf, label="dc_boundary")
    logger.info("DC boundary: %d polygon(s), CRS=%s", len(gdf), gdf.crs)
    return gdf


def load_watersheds(dc_boundary: gpd.GeoDataFrame):
    """Load DOEE DC Watersheds (HUC-10 level, 3 major basins)."""
    path = RAW / "hydrology" / "dc_watersheds.geojson"
    gdf = gpd.read_file(path)
    gdf = reproject(gdf, DC_CRS)
    gdf = validate_and_fix(gdf, label="dc_watersheds")
    gdf = calculate_area_km2(gdf)

    logger.info("DC Watersheds: %d, CRS=%s", len(gdf), gdf.crs)
    logger.info("  Columns: %s", list(gdf.columns))

    # Identify name column
    name_cols = [c for c in gdf.columns if "name" in c.lower() or "wshed" in c.lower() or "shed" in c.lower()]
    logger.info("  Candidate name columns: %s", name_cols)

    # Print summary
    for _, row in gdf.iterrows():
        name = row.get("WSHEDNAME") or row.get("NAME") or row.get("name") or "Unknown"
        logger.info("  Watershed: %s — %.2f km²", name, row["area_km2"])

    return gdf


def load_subwatersheds():
    """Load DOEE DC Subwatersheds (TMDL analysis units)."""
    path = RAW / "hydrology" / "dc_subwatersheds.geojson"
    gdf = gpd.read_file(path)
    gdf = reproject(gdf, DC_CRS)
    gdf = validate_and_fix(gdf, label="dc_subwatersheds")
    gdf = calculate_area_km2(gdf)
    logger.info("DC Subwatersheds: %d features", len(gdf))
    logger.info("  Columns: %s", list(gdf.columns))
    return gdf


def load_huc_boundaries():
    """Load USGS WBD HUC-8 and HUC-10 for DC region."""
    results = {}
    for level, fname in [(8, "huc8_dc_region"), (10, "huc10_dc_region")]:
        path = RAW / "hydrology" / f"{fname}.geojson"
        if path.exists():
            gdf = gpd.read_file(path)
            gdf = reproject(gdf, DC_CRS)
            gdf = validate_and_fix(gdf, label=fname)
            gdf = calculate_area_km2(gdf)
            results[level] = gdf
            logger.info("HUC-%d: %d features", level, len(gdf))
        else:
            logger.warning("HUC-%d file not found: %s", level, path)
    return results


def load_hydrography():
    """Load hydrography (stream lines) and waterbodies."""
    streams_path = RAW / "hydrology" / "hydrography.geojson"
    wb_path = RAW / "hydrology" / "waterbodies.geojson"
    nhd_path = RAW / "hydrology" / "nhd_flowlines_dc.geojson"

    streams = gpd.read_file(streams_path)
    streams = reproject(streams, DC_CRS)
    logger.info("Hydrography: %d features", len(streams))
    logger.info("  Columns: %s", list(streams.columns)[:10])

    wb = gpd.read_file(wb_path)
    wb = reproject(wb, DC_CRS)
    logger.info("Waterbodies: %d features", len(wb))

    nhd = gpd.read_file(nhd_path)
    nhd = reproject(nhd, DC_CRS)
    logger.info("NHD Flowlines: %d features", len(nhd))

    return streams, wb, nhd


def make_watershed_map(
    dc_boundary: gpd.GeoDataFrame,
    watersheds: gpd.GeoDataFrame,
    subwatersheds: gpd.GeoDataFrame,
    streams: gpd.GeoDataFrame,
    wb: gpd.GeoDataFrame,
) -> None:
    """Generate a watershed overview map."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 10))

    colors = ["#4393c3", "#92c5de", "#d1e5f0"]

    # --- Left panel: DC Watersheds ---
    ax = axes[0]
    dc_boundary.plot(ax=ax, color="none", edgecolor="#333", linewidth=1.5, zorder=5)
    wb.plot(ax=ax, color="#c6dbef", edgecolor="#4393c3", linewidth=0.3, zorder=3)
    streams.plot(ax=ax, color="#2171b5", linewidth=0.5, zorder=4)

    # Colour each watershed
    name_col = next((c for c in watersheds.columns if "WSHED" in c.upper() or c.upper() == "NAME"), None)
    for i, (_, row) in enumerate(watersheds.iterrows()):
        gpd.GeoDataFrame([row], crs=DC_CRS).plot(
            ax=ax, color=colors[i % len(colors)], edgecolor="#333", linewidth=1.5,
            alpha=0.4, zorder=2
        )
        if name_col:
            centroid = row.geometry.centroid
            ax.annotate(
                str(row[name_col])[:20], xy=(centroid.x, centroid.y),
                ha="center", fontsize=7, fontweight="bold", color="#1a1a1a",
                zorder=6
            )

    ax.set_title("DC Major Watersheds (DOEE)", fontsize=12, fontweight="bold")
    ax.set_axis_off()

    # --- Right panel: DC Subwatersheds ---
    ax = axes[1]
    dc_boundary.plot(ax=ax, color="none", edgecolor="#333", linewidth=1.5, zorder=5)
    wb.plot(ax=ax, color="#c6dbef", edgecolor="#4393c3", linewidth=0.3, zorder=3)
    streams.plot(ax=ax, color="#2171b5", linewidth=0.5, zorder=4)
    subwatersheds.plot(
        ax=ax, color="none", edgecolor="#6a3d9a", linewidth=0.8, zorder=2
    )

    ax.set_title("DC Subwatersheds / TMDL Analysis Units (DOEE)", fontsize=12, fontweight="bold")
    ax.set_axis_off()

    fig.suptitle("The Invisible River — Watershed Geography of Washington, DC",
                 fontsize=14, fontweight="bold", y=1.01)
    plt.tight_layout()
    out_path = MAPS / "01_watersheds.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out_path)


def make_watershed_summary(
    watersheds: gpd.GeoDataFrame,
    subwatersheds: gpd.GeoDataFrame,
    huc: dict,
) -> pd.DataFrame:
    """Build a comparison summary table of watershed layers."""
    rows = []

    # DOEE DC Watersheds
    name_col = next((c for c in watersheds.columns if "WSHED" in c.upper() or c.upper() == "NAME"), None)
    for _, r in watersheds.iterrows():
        rows.append({
            "source": "DOEE DC Watersheds",
            "id": r.get(name_col) or r.get("OBJECTID"),
            "name": str(r.get(name_col) or ""),
            "area_km2": round(r["area_km2"], 2),
            "level": "Major watershed",
        })

    # DOEE Subwatersheds
    sub_name_col = next((c for c in subwatersheds.columns if "NAME" in c.upper() or "SUBSHED" in c.upper()), None)
    for _, r in subwatersheds.iterrows():
        rows.append({
            "source": "DOEE Subwatersheds",
            "id": r.get("OBJECTID"),
            "name": str(r.get(sub_name_col) or ""),
            "area_km2": round(r["area_km2"], 3),
            "level": "TMDL analysis unit",
        })

    # USGS HUC-10
    if 10 in huc:
        for _, r in huc[10].iterrows():
            rows.append({
                "source": "USGS WBD HUC-10",
                "id": r.get("huc10"),
                "name": str(r.get("name") or ""),
                "area_km2": round(r["area_km2"], 2),
                "level": "USGS Watershed",
            })

    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "watershed_summary.csv", index=False)
    logger.info("Saved watershed summary: %d rows", len(df))
    return df


def run() -> None:
    logger.info("=" * 60)
    logger.info("Watershed Analysis")
    logger.info("=" * 60)

    dc_boundary = load_dc_boundary()
    watersheds = load_watersheds(dc_boundary)
    subwatersheds = load_subwatersheds()
    huc = load_huc_boundaries()
    streams, wb, nhd = load_hydrography()

    # Save processed layers
    save_gpkg(watersheds, PROCESSED / "dc_watersheds.gpkg", layer="watersheds")
    save_gpkg(subwatersheds, PROCESSED / "dc_subwatersheds.gpkg", layer="subwatersheds")
    save_gpkg(dc_boundary, PROCESSED / "dc_boundary.gpkg", layer="dc_boundary")
    save_gpkg(streams, PROCESSED / "hydrography.gpkg", layer="streams")
    save_gpkg(wb, PROCESSED / "hydrography.gpkg", layer="waterbodies")
    save_gpkg(nhd, PROCESSED / "hydrography.gpkg", layer="nhd_flowlines")

    if 10 in huc:
        save_gpkg(huc[10], PROCESSED / "huc_boundaries.gpkg", layer="huc10")
    if 8 in huc:
        save_gpkg(huc[8], PROCESSED / "huc_boundaries.gpkg", layer="huc8")

    # Summary table
    summary = make_watershed_summary(watersheds, subwatersheds, huc)
    print("\n" + summary.to_string())

    # Map
    make_watershed_map(dc_boundary, watersheds, subwatersheds, streams, wb)

    logger.info("Watershed analysis complete.")


if __name__ == "__main__":
    run()
