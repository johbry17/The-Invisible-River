"""
analysis/impervious_analysis.py
--------------------------------
Impervious surface analysis by watershed.

Outputs:
  data/processed/impervious_2025_clipped.gpkg
  outputs/tables/impervious_by_watershed.csv
  outputs/maps/03_impervious_surfaces.png
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import (
    DC_CRS, reproject, validate_and_fix, calculate_area_km2, save_gpkg
)

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"

for d in [PROCESSED, TABLES, MAPS]:
    d.mkdir(parents=True, exist_ok=True)


def load_impervious(year: int = 2025) -> gpd.GeoDataFrame:
    path = RAW / "impervious" / f"impervious_{year}.geojson"
    logger.info("Loading impervious surface %d (%.0f MB)...", year, path.stat().st_size / 1e6)
    gdf = gpd.read_file(path)
    gdf = reproject(gdf, DC_CRS)
    gdf = validate_and_fix(gdf, label=f"impervious_{year}")
    gdf = calculate_area_km2(gdf)
    logger.info("  %d features, %.2f km² total impervious",
                len(gdf), gdf["area_km2"].sum())
    logger.info("  Columns: %s", list(gdf.columns)[:12])
    return gdf


def compute_watershed_imperviousness(
    imp: gpd.GeoDataFrame,
    watersheds: gpd.GeoDataFrame,
    subwatersheds: gpd.GeoDataFrame,
    dc_boundary: gpd.GeoDataFrame,
) -> pd.DataFrame:
    """
    Calculate impervious area and percentage for each major watershed
    and each TMDL subwatershed using spatial intersection.

    Uses area-weighted intersection rather than simple spatial join
    so that polygon slivers are handled correctly.
    """
    logger.info("Computing watershed-level imperviousness...")

    rows = []

    # --- DC-wide total ---
    dc_area_km2 = dc_boundary.to_crs(DC_CRS).geometry.area.sum() / 1e6
    # Use geometry.area on the already-projected GeoDataFrame, not the pre-existing
    # area_km2 attribute (which may have been computed in a different CRS context).
    total_imp_km2 = imp.geometry.area.sum() / 1e6
    rows.append({
        "unit": "Washington DC (total)",
        "level": "DC",
        "total_area_km2": round(dc_area_km2, 2),
        "impervious_km2": round(total_imp_km2, 3),
        "impervious_pct": round(100 * total_imp_km2 / dc_area_km2, 1),
    })
    logger.info("  DC total: %.2f km² impervious of %.2f km² (%.1f%%)",
                total_imp_km2, dc_area_km2, 100 * total_imp_km2 / dc_area_km2)

    # --- By major watershed ---
    name_col = next((c for c in watersheds.columns if "WSHED" in c.upper() or c.upper() == "NAME"), None)
    for _, ws_row in watersheds.iterrows():
        ws_name = str(ws_row.get(name_col) or ws_row.get("OBJECTID") or "Unknown")
        ws_geom = gpd.GeoDataFrame([ws_row], crs=DC_CRS)
        ws_area = ws_row.geometry.area / 1e6

        # Clip impervious to this watershed.
        # Use post-clip geometry area; the pre-existing area_km2 attribute carries
        # the original unclipped polygon area and must NOT be summed after clipping.
        clipped = gpd.clip(imp, ws_geom)
        imp_area = clipped.geometry.area.sum() / 1e6

        rows.append({
            "unit": ws_name,
            "level": "Major watershed",
            "total_area_km2": round(ws_area, 2),
            "impervious_km2": round(imp_area, 3),
            "impervious_pct": round(100 * imp_area / ws_area, 1) if ws_area > 0 else 0,
        })
        logger.info("  %s: %.2f km² imp / %.2f km² (%.1f%%)",
                    ws_name, imp_area, ws_area, 100 * imp_area / ws_area)

    # --- By subwatershed ---
    sub_name_col = next((c for c in subwatersheds.columns if "NAME" in c.upper() or "SUBSHED" in c.upper()), None)
    logger.info("Computing subwatershed imperviousness (%d units)...", len(subwatersheds))
    for _, sub_row in subwatersheds.iterrows():
        sub_name = str(sub_row.get(sub_name_col) or sub_row.get("OBJECTID") or "")
        sub_geom = gpd.GeoDataFrame([sub_row], crs=DC_CRS)
        sub_area = sub_row.geometry.area / 1e6

        clipped = gpd.clip(imp, sub_geom)
        # Post-clip geometry area; pre-existing area_km2 is the full polygon area.
        imp_area = clipped.geometry.area.sum() / 1e6

        rows.append({
            "unit": sub_name,
            "level": "Subwatershed",
            "total_area_km2": round(sub_area, 3),
            "impervious_km2": round(imp_area, 4),
            "impervious_pct": round(100 * imp_area / sub_area, 1) if sub_area > 0 else 0,
        })

    df = pd.DataFrame(rows)
    df = df.sort_values(["level", "impervious_pct"], ascending=[True, False])
    df.to_csv(TABLES / "impervious_by_watershed.csv", index=False)
    logger.info("Saved impervious summary: %d rows", len(df))
    return df


def make_impervious_map(
    imp: gpd.GeoDataFrame,
    dc_boundary: gpd.GeoDataFrame,
    watersheds: gpd.GeoDataFrame,
    summary: pd.DataFrame,
) -> None:
    """Two-panel map: impervious distribution + ranked bar chart."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 9),
                             gridspec_kw={"width_ratios": [1.4, 1]})

    # Left: impervious surface map
    ax = axes[0]
    dc_boundary.plot(ax=ax, color="#f0f0f0", edgecolor="none", zorder=1)

    # Colour by impervious type if available, otherwise flat colour
    type_col = next((c for c in imp.columns if "type" in c.lower() or "code" in c.lower()), None)
    if type_col and imp[type_col].nunique() < 15:
        imp.plot(column=type_col, ax=ax, legend=True, cmap="Set2", linewidth=0, zorder=2)
    else:
        imp.plot(ax=ax, color="#d6604d", linewidth=0, alpha=0.7, zorder=2)

    watersheds.plot(ax=ax, color="none", edgecolor="#333", linewidth=1.5, zorder=3)
    dc_boundary.plot(ax=ax, color="none", edgecolor="#222", linewidth=2, zorder=4)

    ax.set_title("Impervious Surfaces 2025\n(DOEE / DC GIS)", fontsize=11, fontweight="bold")
    ax.set_axis_off()

    # Right: bar chart of % impervious by unit
    ax2 = axes[1]
    ws_rows = summary[summary["level"] == "Major watershed"].sort_values("impervious_pct", ascending=True)
    dc_row = summary[summary["level"] == "DC"]

    bars = ax2.barh(ws_rows["unit"], ws_rows["impervious_pct"], color="#d6604d", alpha=0.85)
    if not dc_row.empty:
        dc_pct = float(dc_row["impervious_pct"].iloc[0])
        ax2.axvline(dc_pct, color="#222", linewidth=1.5, linestyle="--",
                    label=f"DC average ({dc_pct:.1f}%)")
        ax2.legend(fontsize=9)

    for bar, (_, row) in zip(bars, ws_rows.iterrows()):
        ax2.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                 f"{row['impervious_pct']:.1f}%\n({row['impervious_km2']:.1f} km²)",
                 va="center", fontsize=9)

    ax2.set_xlabel("Impervious Surface (%)", fontsize=10)
    ax2.set_title("Impervious Cover by Major Watershed", fontsize=11, fontweight="bold")
    ax2.set_xlim(0, max(ws_rows["impervious_pct"].max() * 1.25, 60))
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("The Invisible River — Impervious Surface Analysis",
                 fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout()
    out = MAPS / "03_impervious_surfaces.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out)


def run():
    logger.info("=" * 60)
    logger.info("Impervious Surface Analysis")
    logger.info("=" * 60)

    watersheds_path = PROCESSED / "dc_watersheds.gpkg"
    subwatersheds_path = PROCESSED / "dc_subwatersheds.gpkg"
    boundary_path = PROCESSED / "dc_boundary.gpkg"

    # Require watershed analysis to have run first
    if not watersheds_path.exists():
        logger.error("Run watershed_analysis.py first.")
        return

    watersheds = gpd.read_file(watersheds_path, layer="watersheds")
    subwatersheds = gpd.read_file(subwatersheds_path, layer="subwatersheds")
    dc_boundary = gpd.read_file(boundary_path, layer="dc_boundary")

    imp = load_impervious(2025)

    # Save processed version
    save_gpkg(imp, PROCESSED / "impervious_2025.gpkg", layer="impervious_2025")

    summary = compute_watershed_imperviousness(imp, watersheds, subwatersheds, dc_boundary)
    print("\nWatershed Imperviousness Summary:")
    print(summary[summary["level"].isin(["DC", "Major watershed"])].to_string(index=False))

    make_impervious_map(imp, dc_boundary, watersheds, summary)
    logger.info("Impervious analysis complete.")


if __name__ == "__main__":
    run()
