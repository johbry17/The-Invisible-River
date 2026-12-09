"""
analysis/dem_analysis.py
------------------------
LiDAR DEM inspection, hillshade generation, and terrain visualization.

The 1-meter DEM (demaoi.tif) is part of the USGS StreamStats DC data release
(DOI: 10.5066/P9AJLI3I). It shares the same spatial extent, resolution, and
CRS (EPSG:26985) as the flow accumulation (Cat.tif) and flow direction (Fdr.tif)
rasters — all three are co-registered.

Outputs:
  data/interim/dc_hillshade.tif         — 1-m hillshade derived from DEM
  outputs/maps/02_terrain_hydrology.png — updated terrain overview map
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import rasterio
from rasterio import features
from rasterio.enums import Resampling
from rasterio.transform import Affine
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.processing.spatial import DC_CRS, reproject

logging.basicConfig(level=logging.INFO, format="%(levelname)-8s %(message)s")
logger = logging.getLogger(__name__)

RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
MAPS = ROOT / "outputs" / "maps"
INTERIM.mkdir(parents=True, exist_ok=True)
MAPS.mkdir(parents=True, exist_ok=True)

DEM_PATH = RAW / "elevation" / "dem_tif" / "demaoi.tif"
CAT_PATH = RAW / "elevation" / "cat_tif" / "Cat.tif"
FDR_PATH = RAW / "elevation" / "fdr_tif" / "Fdr.tif"
HILLSHADE_PATH = INTERIM / "dc_hillshade.tif"


def read_overview(path: Path, target_px: int = 1024,
                  resampling: Resampling = Resampling.bilinear) -> tuple:
    """Read a raster downsampled to ~target_px for visualization.

    Use Resampling.nearest for categorical integer rasters (flow direction).
    """
    with rasterio.open(path) as ds:
        scale = max(ds.width, ds.height) / target_px
        out_w = max(1, int(ds.width / scale))
        out_h = max(1, int(ds.height / scale))
        data = ds.read(1, out_shape=(out_h, out_w), resampling=resampling)
        nodata = ds.nodata
        meta = {
            "crs": ds.crs, "transform": ds.transform,
            "width": ds.width, "height": ds.height,
            "nodata": nodata, "dtype": ds.dtypes[0],
            "bounds": ds.bounds, "res": ds.res,
        }
    if nodata is not None:
        data = np.where(data == nodata, np.nan, data.astype(float))
    return data, meta


def generate_hillshade(dem_path: Path, out_path: Path,
                        azimuth: float = 315.0, altitude: float = 45.0,
                        target_px: int = 2048) -> Path:
    """Generate a hillshade from the DEM and save as GeoTIFF.

    Uses a simplified analytical hillshade formula applied to the downsampled
    DEM (not the full 7 GB file) to avoid memory issues. The result is stored
    as an interim product, not a replacement for a QGIS-generated hillshade.
    """
    logger.info("Generating hillshade from %s...", dem_path.name)
    with rasterio.open(dem_path) as ds:
        scale = max(ds.width, ds.height) / target_px
        out_w = max(1, int(ds.width / scale))
        out_h = max(1, int(ds.height / scale))
        data = ds.read(1, out_shape=(out_h, out_w), resampling=Resampling.bilinear)
        nodata = ds.nodata
        res_x, res_y = ds.res
        # Adjust transform for downsampled grid
        t = ds.transform
        new_transform = Affine(t.a * scale, t.b, t.c, t.d, t.e * scale, t.f)
        profile = ds.profile.copy()
        profile.update(width=out_w, height=out_h, transform=new_transform,
                       dtype="float32", count=1, nodata=-1.0)

    dem = np.where(data == nodata, np.nan, data.astype(float)) if nodata is not None else data.astype(float)

    # Gradient-based hillshade (Burrough & McDonell 1998 / Horn 1981)
    # Cell size in metres (adjusted for downsampling)
    cell = res_x * scale
    dz_dy, dz_dx = np.gradient(np.nan_to_num(dem), cell, cell)

    az_rad = np.radians(360.0 - azimuth + 90.0)
    alt_rad = np.radians(altitude)

    slope = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))
    aspect = np.arctan2(-dz_dy, dz_dx)

    hs = (np.cos(alt_rad) * np.cos(slope) +
          np.sin(alt_rad) * np.sin(slope) * np.cos(az_rad - aspect))
    hs = np.clip(hs, 0, 1).astype("float32")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(hs, 1)

    logger.info("Hillshade saved: %s (%.1f MB)", out_path.name, out_path.stat().st_size / 1e6)
    return out_path


def make_terrain_map(dem_data, cat_data, fdr_data,
                     dem_meta, cat_meta, fdr_meta) -> None:
    """Three-panel: hillshade+elevation, flow accumulation, flow direction."""
    fig, axes = plt.subplots(1, 3, figsize=(21, 8))

    # --- Panel 1: DEM elevation ---
    ax = axes[0]
    p2, p98 = np.nanpercentile(dem_data, [2, 98])
    im = ax.imshow(dem_data, cmap="terrain", vmin=p2, vmax=p98, aspect="equal")
    plt.colorbar(im, ax=ax, fraction=0.03, pad=0.02, label="Elevation (m)")
    ax.set_title("LiDAR DEM — Elevation (1 m)\n"
                 "USGS StreamStats, DOI: 10.5066/P9AJLI3I",
                 fontsize=9, fontweight="bold")
    ax.axis("off")

    # --- Panel 2: Flow accumulation (log scale) ---
    ax = axes[1]
    # D8 flow accumulation: values are upstream pixel counts.
    # In a 1-m raster, 1 count = 1 m².  Log-transform for visualization.
    cat_log = np.where(cat_data > 0, np.log10(cat_data + 1), np.nan)
    im2 = ax.imshow(cat_log, cmap="YlGnBu", aspect="equal",
                    vmin=0, vmax=np.nanpercentile(cat_log, 98))
    plt.colorbar(im2, ax=ax, fraction=0.03, pad=0.02,
                 label="log₁₀(flow accumulation, pixels)")
    ax.set_title("Pipe-Informed Flow Accumulation (1 m)\n"
                 "High values trace channel network",
                 fontsize=9, fontweight="bold")
    ax.axis("off")

    # --- Panel 3: Flow direction (D8, power-of-2 encoding) ---
    ax = axes[2]
    # D8 encoding: 1=E, 2=SE, 4=S, 8=SW, 16=W, 32=NW, 64=N, 128=NE
    # Remap to 0–7 for colour cycling
    dir_map = {1: 0, 2: 1, 4: 2, 8: 3, 16: 4, 32: 5, 64: 6, 128: 7}
    fdr_remapped = np.full_like(fdr_data, np.nan)
    for val, idx in dir_map.items():
        fdr_remapped[fdr_data == val] = idx
    im3 = ax.imshow(fdr_remapped, cmap="hsv", aspect="equal", vmin=0, vmax=7)
    cbar = plt.colorbar(im3, ax=ax, fraction=0.03, pad=0.02, ticks=[0,1,2,3,4,5,6,7])
    cbar.set_ticklabels(["E","SE","S","SW","W","NW","N","NE"])
    ax.set_title("Pipe-Informed Flow Direction (D8)\n"
                 "Powers-of-2 encoding: 1=E … 128=NE",
                 fontsize=9, fontweight="bold")
    ax.axis("off")

    fig.suptitle(
        "The Invisible River — Terrain & Drainage\n"
        "USGS DC StreamStats 1-m LiDAR Products (DOI: 10.5066/P9AJLI3I)\n"
        "All three rasters co-registered: 44,419 × 40,709 px, EPSG:26985",
        fontsize=11, fontweight="bold",
    )
    plt.tight_layout()
    out = MAPS / "02_terrain_hydrology.png"
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved map: %s", out)


def run() -> None:
    logger.info("=" * 60)
    logger.info("DEM & Terrain Analysis")
    logger.info("=" * 60)

    for label, path in [("DEM", DEM_PATH), ("Cat.tif", CAT_PATH), ("Fdr.tif", FDR_PATH)]:
        if not path.exists():
            logger.error("%s not found: %s", label, path)
            return
        logger.info("%s: %.2f GB", label, path.stat().st_size / 1e9)

    # Generate hillshade (interim product)
    if not HILLSHADE_PATH.exists():
        generate_hillshade(DEM_PATH, HILLSHADE_PATH)
    else:
        logger.info("Hillshade already exists: %s", HILLSHADE_PATH.name)

    # Read overviews for visualization
    logger.info("Reading overview arrays...")
    dem_data, dem_meta = read_overview(DEM_PATH)
    cat_data, cat_meta = read_overview(CAT_PATH, target_px=1024)
    # Flow direction is categorical: use nearest-neighbour to preserve D8 power-of-2 values
    fdr_data, fdr_meta = read_overview(FDR_PATH, target_px=1024, resampling=Resampling.nearest)

    logger.info("DEM: %.2f – %.2f m (valid %.1f%%)",
                np.nanmin(dem_data), np.nanmax(dem_data),
                100 * np.sum(~np.isnan(dem_data)) / dem_data.size)
    logger.info("Cat.tif NoData: %s, D8 Fdr unique values (sample): %s",
                cat_meta["nodata"],
                np.unique(fdr_data[~np.isnan(fdr_data)])[:12])

    make_terrain_map(dem_data, cat_data, fdr_data, dem_meta, cat_meta, fdr_meta)
    logger.info("DEM analysis complete.")


if __name__ == "__main__":
    run()
