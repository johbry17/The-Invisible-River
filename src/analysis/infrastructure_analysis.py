"""
analysis/infrastructure_analysis.py
------------------------------------
Stormwater and green infrastructure analysis.

Outputs:
  data/processed/stormwater_infrastructure.gpkg
  outputs/tables/infrastructure_summary.csv
  outputs/maps/05_stormwater_infrastructure.png
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import DC_CRS, reproject, validate_and_fix, calculate_area_km2, save_gpkg

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
for d in [PROCESSED, TABLES, MAPS]:
    d.mkdir(parents=True, exist_ok=True)


def load_infrastructure():
    """Load all stormwater and sewer infrastructure layers."""
    layers = {}
    specs = [
        ("css_area",        "stormwater", "Combined Sewer System Area"),
        ("css_sewershed",   "stormwater", "CSS Sewershed"),
        ("ms4_area",        "stormwater", "MS4 Area"),
        ("ms4_sewershed",   "stormwater", "MS4 Sewershed"),
        ("ms4_outfalls",    "stormwater", "MS4 Outfalls"),
        ("storm_drains_doee","stormwater","Storm Drains (DOEE)"),
        ("doee_bmp",        "stormwater", "DOEE Best Management Practices (Green Infrastructure)"),
    ]
    for stem, theme, label in specs:
        path = RAW / theme / f"{stem}.geojson"
        if path.exists():
            gdf = gpd.read_file(path)
            gdf = reproject(gdf, DC_CRS)
            gdf = validate_and_fix(gdf, label=stem)
            if gdf.geometry.geom_type.iloc[0] == "Polygon" or \
               gdf.geometry.geom_type.iloc[0] == "MultiPolygon":
                gdf = calculate_area_km2(gdf)
            layers[stem] = (gdf, label)
            logger.info("%-45s %6d features  cols: %s",
                        label, len(gdf), list(gdf.columns)[:6])
    return layers


def summarise_bmp(gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    """Summarise green infrastructure (BMP) types and counts."""
    logger.info("BMP columns: %s", list(gdf.columns)[:15])

    # Find type/category column
    type_col = next(
        (c for c in gdf.columns if any(k in c.lower()
         for k in ["type", "category", "bmp", "practice", "ftype"])),
        None
    )
    logger.info("BMP type column: %s", type_col)

    rows = []
    if type_col:
        for btype, group in gdf.groupby(type_col):
            rows.append({"bmp_type": str(btype), "count": len(group)})
        df = pd.DataFrame(rows).sort_values("count", ascending=False)
    else:
        df = pd.DataFrame([{"bmp_type": "All (type unknown)", "count": len(gdf)}])

    logger.info("BMP summary:\n%s", df.to_string(index=False))
    return df


def make_infrastructure_map(layers: dict, dc_boundary: gpd.GeoDataFrame, watersheds: gpd.GeoDataFrame) -> None:
    """Four-panel stormwater infrastructure map."""
    fig, axes = plt.subplots(2, 2, figsize=(16, 14))
    axes_flat = axes.flatten()

    panels = [
        ("css_area",     "ms4_area",      "Sewer System Areas\n(CSS=orange, MS4=blue)"),
        ("ms4_outfalls", "storm_drains_doee", "MS4 Outfalls & Storm Drains"),
        ("doee_bmp",     None,            "Green Infrastructure (DOEE BMPs)"),
        ("css_sewershed","ms4_sewershed", "Sewersheds\n(CSS=red, MS4=blue)"),
    ]

    for ax, (layer1, layer2, title) in zip(axes_flat, panels):
        dc_boundary.plot(ax=ax, color="#f5f5f0", edgecolor="none", zorder=1)
        watersheds.plot(ax=ax, color="none", edgecolor="#bbb", linewidth=0.8, zorder=4)

        if layer1 and layer1 in layers:
            gdf1, _ = layers[layer1]
            color1 = "#f4a582" if "css" in layer1 else "#74add1"
            gdf1.plot(ax=ax, color=color1, edgecolor="none", alpha=0.6, zorder=2,
                      markersize=1 if gdf1.geom_type.iloc[0] == "Point" else None)

        if layer2 and layer2 in layers:
            gdf2, _ = layers[layer2]
            color2 = "#4393c3" if "ms4" in layer2 or "drain" in layer2 else "#92c5de"
            gdf2.plot(ax=ax, color=color2, edgecolor="none", alpha=0.7, zorder=3,
                      markersize=2 if gdf2.geom_type.iloc[0] == "Point" else None)

        dc_boundary.plot(ax=ax, color="none", edgecolor="#222", linewidth=1.5, zorder=5)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_axis_off()

    fig.suptitle("The Invisible River — Stormwater & Sewer Infrastructure", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = MAPS / "05_stormwater_infrastructure.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out)


def make_summary_table(layers: dict) -> pd.DataFrame:
    rows = []
    for stem, (gdf, label) in layers.items():
        row = {"layer": label, "features": len(gdf)}
        geomtype = gdf.geom_type.mode().iloc[0] if len(gdf) > 0 else "unknown"
        row["geometry_type"] = geomtype
        if "area_km2" in gdf.columns:
            row["total_area_km2"] = round(gdf["area_km2"].sum(), 2)
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "infrastructure_summary.csv", index=False)
    return df


def run():
    logger.info("=" * 60)
    logger.info("Infrastructure Analysis")
    logger.info("=" * 60)

    watersheds_path = PROCESSED / "dc_watersheds.gpkg"
    boundary_path = PROCESSED / "dc_boundary.gpkg"
    if not watersheds_path.exists():
        logger.error("Run watershed_analysis.py first.")
        return

    watersheds = gpd.read_file(watersheds_path, layer="watersheds")
    dc_boundary = gpd.read_file(boundary_path, layer="dc_boundary")

    layers = load_infrastructure()

    # Save to GeoPackage
    for stem, (gdf, label) in layers.items():
        save_gpkg(gdf, PROCESSED / "stormwater_infrastructure.gpkg", layer=stem)

    # BMP analysis
    if "doee_bmp" in layers:
        bmp_summary = summarise_bmp(layers["doee_bmp"][0])
        bmp_summary.to_csv(TABLES / "bmp_types.csv", index=False)

    # Summary table
    summary = make_summary_table(layers)
    print("\nInfrastructure Layer Summary:")
    print(summary.to_string(index=False))

    make_infrastructure_map(layers, dc_boundary, watersheds)
    logger.info("Infrastructure analysis complete.")


if __name__ == "__main__":
    run()
