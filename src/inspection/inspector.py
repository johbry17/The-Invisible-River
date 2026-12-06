"""
inspection/inspector.py
-----------------------
Quick, standardised inspection utilities for vector and raster datasets.
Each function prints a compact summary and returns a dict suitable for
logging to the dataset catalog.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Union

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.crs import CRS
from shapely.validation import make_valid

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Vector inspection
# ---------------------------------------------------------------------------

def inspect_vector(
    path: Union[str, Path],
    *,
    sample_rows: int = 3,
    validate_geom: bool = True,
) -> dict:
    """Load and summarise a vector dataset.

    Returns a dict with geometry type, CRS, feature count, bounding box,
    column names, and (optionally) geometry validity counts.
    """
    path = Path(path)
    logger.info("Inspecting vector: %s", path.name)
    gdf = gpd.read_file(path)

    info = {
        "file": str(path),
        "driver": path.suffix.lstrip(".").upper(),
        "feature_count": len(gdf),
        "geometry_types": list(gdf.geom_type.value_counts().to_dict().keys()),
        "crs": str(gdf.crs),
        "crs_epsg": gdf.crs.to_epsg() if gdf.crs else None,
        "columns": list(gdf.columns),
        "bbox": list(gdf.total_bounds),
    }

    if validate_geom and "geometry" in gdf.columns:
        invalid = (~gdf.geometry.is_valid).sum()
        null_geom = gdf.geometry.isna().sum()
        info["invalid_geometries"] = int(invalid)
        info["null_geometries"] = int(null_geom)

    _print_vector_summary(info, gdf, sample_rows)
    return info


def _print_vector_summary(info: dict, gdf: gpd.GeoDataFrame, sample_rows: int) -> None:
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"  {Path(info['file']).name}")
    print(sep)
    print(f"  Features  : {info['feature_count']:,}")
    print(f"  Geom types: {', '.join(info['geometry_types'])}")
    print(f"  CRS       : {info['crs']}")
    print(f"  Columns   : {', '.join(str(c) for c in info['columns'])}")
    bbox = info["bbox"]
    print(f"  BBox      : xmin={bbox[0]:.4f} ymin={bbox[1]:.4f} xmax={bbox[2]:.4f} ymax={bbox[3]:.4f}")
    if "invalid_geometries" in info:
        print(f"  Invalid geom: {info['invalid_geometries']}  |  Null geom: {info['null_geometries']}")
    if sample_rows > 0 and len(gdf) > 0:
        print(f"\n  Sample rows ({min(sample_rows, len(gdf))}):")
        display_cols = [c for c in gdf.columns if c != "geometry"][:8]
        print(gdf[display_cols].head(sample_rows).to_string(index=False))
    print(sep)


def fix_geometries(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Return a copy of *gdf* with invalid geometries repaired via make_valid."""
    mask = ~gdf.geometry.is_valid
    if mask.any():
        logger.warning("Repairing %d invalid geometries", mask.sum())
        gdf = gdf.copy()
        gdf.loc[mask, "geometry"] = gdf.loc[mask, "geometry"].apply(make_valid)
    return gdf


# ---------------------------------------------------------------------------
# Raster inspection
# ---------------------------------------------------------------------------

def inspect_raster(path: Union[str, Path]) -> dict:
    """Summarise a raster dataset (bands, CRS, resolution, nodata, stats)."""
    path = Path(path)
    logger.info("Inspecting raster: %s", path.name)

    with rasterio.open(path) as ds:
        info = {
            "file": str(path),
            "driver": ds.driver,
            "width": ds.width,
            "height": ds.height,
            "band_count": ds.count,
            "dtype": ds.dtypes[0],
            "crs": str(ds.crs),
            "crs_epsg": ds.crs.to_epsg() if ds.crs else None,
            "transform": list(ds.transform),
            "res_x": ds.res[0],
            "res_y": ds.res[1],
            "nodata": ds.nodata,
            "bbox": list(ds.bounds),
            "file_size_mb": round(path.stat().st_size / 1e6, 2),
        }
        # Per-band stats for small-ish rasters (sample at most 1 M pixels)
        stats = []
        for i in range(1, ds.count + 1):
            data = ds.read(i, out_shape=(min(ds.height, 1024), min(ds.width, 1024)))
            nodata = ds.nodata
            mask = data != nodata if nodata is not None else np.ones_like(data, dtype=bool)
            valid = data[mask]
            if valid.size:
                stats.append({
                    "band": i,
                    "min": float(valid.min()),
                    "max": float(valid.max()),
                    "mean": float(valid.mean()),
                    "std": float(valid.std()),
                    "valid_pixels_pct": round(100 * valid.size / data.size, 1),
                })
            else:
                stats.append({"band": i, "note": "all nodata"})
        info["band_stats"] = stats

    _print_raster_summary(info)
    return info


def _print_raster_summary(info: dict) -> None:
    sep = "─" * 60
    print(f"\n{sep}")
    print(f"  {Path(info['file']).name}")
    print(sep)
    print(f"  Size      : {info['width']} × {info['height']} px  ({info['band_count']} band(s))")
    print(f"  Dtype     : {info['dtype']}")
    print(f"  CRS       : {info['crs']}")
    print(f"  Resolution: {info['res_x']:.4f} × {info['res_y']:.4f} map units/px")
    print(f"  NoData    : {info['nodata']}")
    bbox = info["bbox"]
    print(f"  BBox      : {bbox[0]:.4f} {bbox[1]:.4f} {bbox[2]:.4f} {bbox[3]:.4f}")
    print(f"  File size : {info['file_size_mb']:.2f} MB")
    for s in info["band_stats"]:
        if "min" in s:
            print(f"  Band {s['band']:2d}   : min={s['min']:.3f} max={s['max']:.3f} "
                  f"mean={s['mean']:.3f} valid={s['valid_pixels_pct']:.1f}%")
    print(sep)
