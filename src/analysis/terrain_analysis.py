"""
analysis/terrain_analysis.py
-----------------------------
Flow accumulation and flow direction raster inspection and visualization.

Outputs:
  outputs/maps/02_terrain_hydrology.png
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import rasterio
from rasterio.plot import show
from rasterio.enums import Resampling
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.inspection.inspector import inspect_raster
from src.processing.spatial import DC_CRS, reproject

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
MAPS = ROOT / "outputs" / "maps"
MAPS.mkdir(parents=True, exist_ok=True)


def load_raster_overview(path: Path, target_px: int = 1024):
    """Read a raster downsampled to roughly target_px × target_px for visualization."""
    with rasterio.open(path) as ds:
        scale = max(ds.width, ds.height) / target_px
        out_w = max(1, int(ds.width / scale))
        out_h = max(1, int(ds.height / scale))
        data = ds.read(1, out_shape=(out_h, out_w), resampling=Resampling.average)
        nodata = ds.nodata
        transform = ds.transform
        crs = ds.crs
    if nodata is not None:
        data = np.where(data == nodata, np.nan, data.astype(float))
    else:
        data = data.astype(float)
    return data, transform, crs


def make_terrain_map(
    cat_path: Path,
    fdr_path: Path,
    dc_boundary: gpd.GeoDataFrame,
) -> None:
    """Two-panel: flow accumulation (log) + flow direction."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 9))

    # --- Flow accumulation (Cat.tif) ---
    ax = axes[0]
    logger.info("Loading flow accumulation raster...")
    cat_data, cat_tf, cat_crs = load_raster_overview(cat_path)

    # Log-transform for visualization (flow accumulation spans many orders of magnitude)
    cat_log = np.where(cat_data > 0, np.log10(cat_data + 1), np.nan)
    logger.info("  Cat value range: %.0f – %.0f", np.nanmin(cat_data), np.nanmax(cat_data))

    im = ax.imshow(cat_log, cmap="YlGnBu", aspect="equal",
                   vmin=0, vmax=np.nanpercentile(cat_log, 98))
    plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02, label="log₁₀(flow accumulation)")
    ax.set_title("USGS Pipe-Informed Flow Accumulation\n(1-m LiDAR, stormwater-conditioned)",
                 fontsize=10, fontweight="bold")
    ax.axis("off")

    # --- Flow direction (Fdr.tif) ---
    ax = axes[1]
    logger.info("Loading flow direction raster...")
    fdr_data, fdr_tf, fdr_crs = load_raster_overview(fdr_path)

    # Flow direction uses power-of-2 encoding (1=E, 2=SE, 4=S, 8=SW, 16=W, 32=NW, 64=N, 128=NE)
    unique_dirs = np.unique(fdr_data[~np.isnan(fdr_data)])
    logger.info("  Fdr unique values: %s", unique_dirs[:12])

    cmap_dir = plt.cm.get_cmap("hsv", 8)
    # Remap power-of-2 values to 0-7
    dir_map = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4, 32: 5, 64: 6, 128: 7}
    fdr_remapped = np.full_like(fdr_data, np.nan)
    for val, idx in dir_map.items():
        fdr_remapped[fdr_data == val] = idx

    im2 = ax.imshow(fdr_remapped, cmap="hsv", aspect="equal", vmin=0, vmax=7)
    plt.colorbar(im2, ax=ax, fraction=0.03, pad=0.02,
                 label="Flow direction (0=E → 7=NE, clockwise)")
    ax.set_title("USGS Pipe-Informed Flow Direction\n(1-m LiDAR, stormwater-conditioned)",
                 fontsize=10, fontweight="bold")
    ax.axis("off")

    fig.suptitle("The Invisible River — Terrain & Drainage Analysis\n"
                 "(USGS DC StreamStats, DOI: 10.5066/P9AJLI3I)",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = MAPS / "02_terrain_hydrology.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out)


def run():
    logger.info("=" * 60)
    logger.info("Terrain & Hydrology Analysis")
    logger.info("=" * 60)

    cat_path = RAW / "elevation" / "cat_tif" / "Cat.tif"
    fdr_path = RAW / "elevation" / "fdr_tif" / "Fdr.tif"

    if not cat_path.exists():
        logger.error("Cat.tif not found at %s", cat_path)
        return
    if not fdr_path.exists():
        logger.error("Fdr.tif not found at %s", fdr_path)
        return

    # Inspect rasters
    logger.info("Flow Accumulation (Cat.tif):")
    try:
        inspect_raster(cat_path)
    except Exception as e:
        logger.warning("inspect_raster Cat.tif: %s", e)

    logger.info("Flow Direction (Fdr.tif):")
    try:
        inspect_raster(fdr_path)
    except Exception as e:
        logger.warning("inspect_raster Fdr.tif: %s", e)

    boundary_path = PROCESSED / "dc_boundary.gpkg"
    dc_boundary = gpd.read_file(boundary_path, layer="dc_boundary") if boundary_path.exists() else None

    make_terrain_map(cat_path, fdr_path, dc_boundary)
    logger.info("Terrain analysis complete.")


if __name__ == "__main__":
    run()
