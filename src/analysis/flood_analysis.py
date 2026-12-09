"""
analysis/flood_analysis.py
--------------------------
Flood exposure analysis: FEMA floodplains, DOEE integrated flood model,
tidal hazard, and green infrastructure summary.

Outputs:
  data/processed/flood_hazard.gpkg
  outputs/tables/flood_by_watershed.csv
  outputs/maps/07_flood_exposure.png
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


def load_flood_layers() -> dict:
    """Load all flood-related layers from raw data.

    For the FEMA NFHL layers, also creates a SFHA-filtered version containing
    only the Special Flood Hazard Area polygons (Zone A, AE, AH, AO, A99, VE, V).
    Zone X (minimal / 500-year hazard) covers most of DC and must not be treated
    as equivalent to the 100-year flood hazard.
    """
    layers = {}

    # FEMA SFHA zone designations (100-year flood + coastal)
    SFHA_ZONES = {"A", "AE", "AH", "AO", "A99", "VE", "V", "AR"}

    specs = [
        ("floodplains_2023", "flood", "FEMA NFHL Floodplains 2023"),
        ("flood_model_100yr", "flood", "DOEE Integrated Flood Model 100-year"),
        ("flood_model_1yr",   "flood", "DOEE Integrated Flood Model 1-year"),
        ("tidal_flood_hazard","flood", "Tidal Shoreline Flood Hazard"),
        ("hurricane_storm_surge","flood","Hurricane Storm Surge"),
        ("crs_sfha",          "flood", "CRS Special Flood Hazard Areas"),
        ("floodplains_2016",  "flood", "FEMA NFHL Floodplains 2016"),
    ]

    for stem, theme, label in specs:
        path = RAW / theme / f"{stem}.geojson"
        if path.exists():
            gdf = gpd.read_file(path)
            gdf = reproject(gdf, DC_CRS)
            gdf = validate_and_fix(gdf, label=stem)
            # Recalculate area in projected CRS (not stored attribute)
            gdf["geom_area_km2"] = gdf.geometry.area / 1e6
            total_area = gdf["geom_area_km2"].sum()
            layers[stem] = (gdf, label)
            logger.info("%-35s %4d features  %.2f km²  cols: %s",
                        label, len(gdf), total_area,
                        list(gdf.columns)[:6])

            # For FEMA layers, add an SFHA-filtered version
            if "floodplains" in stem and "FLD_ZONE" in gdf.columns:
                sfha = gdf[gdf["FLD_ZONE"].isin(SFHA_ZONES)].copy()
                sfha_key = stem + "_sfha"
                sfha_label = label + " (SFHA only: Zone A/AE)"
                layers[sfha_key] = (sfha, sfha_label)
                logger.info("  → SFHA filter: %d features  %.2f km²",
                            len(sfha), sfha["geom_area_km2"].sum())
        else:
            logger.warning("Missing: %s", path)

    return layers


def inspect_floodplain_attributes(gdf: gpd.GeoDataFrame) -> None:
    """Print unique flood zone categories."""
    zone_cols = [c for c in gdf.columns if "zone" in c.lower() or "fld" in c.lower()
                 or "flood" in c.lower() or "type" in c.lower()]
    logger.info("Floodplain attribute columns: %s", zone_cols)
    for col in zone_cols[:3]:
        if col in gdf.columns:
            logger.info("  %s unique values: %s", col, gdf[col].dropna().unique()[:10])


def compute_flood_exposure_by_watershed(
    flood_layers: dict,
    watersheds: gpd.GeoDataFrame,
) -> pd.DataFrame:
    """Calculate flood hazard area and % within each major watershed."""
    name_col = next((c for c in watersheds.columns if "WSHED" in c.upper() or c.upper() == "NAME"), None)
    rows = []

    for stem, (flood_gdf, label) in flood_layers.items():
        if "1yr" in stem:
            continue  # Skip 1-year for the main summary

        for _, ws_row in watersheds.iterrows():
            ws_name = str(ws_row.get(name_col) or ws_row.get("OBJECTID") or "Unknown")
            ws_geom = gpd.GeoDataFrame([ws_row], crs=DC_CRS)
            ws_area_km2 = ws_row.geometry.area / 1e6

            try:
                clipped = gpd.clip(flood_gdf, ws_geom)
                # Use post-clip geometry area, not the pre-existing area_km2 attribute,
                # which carries the original (unclipped) polygon area.
                flood_area = clipped.geometry.area.sum() / 1e6
            except Exception as exc:
                logger.warning("Clip failed for %s / %s: %s", stem, ws_name, exc)
                flood_area = np.nan

            rows.append({
                "watershed": ws_name,
                "flood_layer": label,
                "watershed_area_km2": round(ws_area_km2, 2),
                "flood_area_km2": round(flood_area, 3) if not np.isnan(flood_area) else None,
                "flood_pct": round(100 * flood_area / ws_area_km2, 1)
                             if ws_area_km2 > 0 and not np.isnan(flood_area) else None,
            })

    df = pd.DataFrame(rows)
    df.to_csv(TABLES / "flood_by_watershed.csv", index=False)
    logger.info("Saved flood exposure table: %d rows", len(df))
    return df


def make_flood_map(
    flood_layers: dict,
    dc_boundary: gpd.GeoDataFrame,
    watersheds: gpd.GeoDataFrame,
) -> None:
    """Four-panel flood exposure map."""
    fig, axes = plt.subplots(2, 2, figsize=(16, 14))
    axes = axes.flatten()

    panel_specs = [
        ("floodplains_2023",   "FEMA Floodplains 2023",         "#4393c3"),
        ("flood_model_100yr",  "DOEE Flood Model 100-year",     "#d6604d"),
        ("flood_model_1yr",    "DOEE Flood Model 1-year",       "#f4a582"),
        ("tidal_flood_hazard", "Tidal Shoreline Flood Hazard",  "#74add1"),
    ]

    for ax, (stem, title, color) in zip(axes, panel_specs):
        dc_boundary.plot(ax=ax, color="#f5f5f0", edgecolor="none", zorder=1)
        if stem in flood_layers:
            gdf, _ = flood_layers[stem]
            gdf.plot(ax=ax, color=color, edgecolor="none", alpha=0.65, zorder=2)
        watersheds.plot(ax=ax, color="none", edgecolor="#333", linewidth=1.0, zorder=3)
        dc_boundary.plot(ax=ax, color="none", edgecolor="#111", linewidth=1.5, zorder=4)
        ax.set_title(title, fontsize=10, fontweight="bold")
        ax.set_axis_off()

    fig.suptitle("The Invisible River — Flood Exposure, Washington DC",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = MAPS / "07_flood_exposure.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out)


def run():
    logger.info("=" * 60)
    logger.info("Flood Exposure Analysis")
    logger.info("=" * 60)

    watersheds_path = PROCESSED / "dc_watersheds.gpkg"
    boundary_path = PROCESSED / "dc_boundary.gpkg"
    if not watersheds_path.exists():
        logger.error("Run watershed_analysis.py first.")
        return

    watersheds = gpd.read_file(watersheds_path, layer="watersheds")
    dc_boundary = gpd.read_file(boundary_path, layer="dc_boundary")

    flood_layers = load_flood_layers()

    # Inspect FEMA floodplain attributes
    if "floodplains_2023" in flood_layers:
        inspect_floodplain_attributes(flood_layers["floodplains_2023"][0])

    # Save processed layers
    for stem, (gdf, label) in flood_layers.items():
        save_gpkg(gdf, PROCESSED / "flood_hazard.gpkg", layer=stem)

    # Watershed-level flood exposure
    df = compute_flood_exposure_by_watershed(flood_layers, watersheds)
    print("\nFlood Exposure by Watershed (100-yr scenario):")
    pivot = df[df["flood_layer"].str.contains("100")].pivot_table(
        index="watershed", values=["flood_area_km2", "flood_pct"],
        aggfunc="first"
    )
    if not pivot.empty:
        print(pivot.to_string())

    make_flood_map(flood_layers, dc_boundary, watersheds)
    logger.info("Flood analysis complete.")


if __name__ == "__main__":
    run()
