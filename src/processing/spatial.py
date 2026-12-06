"""
processing/spatial.py
---------------------
Reusable spatial processing helpers used across all thematic layers.

Design principles
-----------------
* Every function that changes CRS must do so explicitly and log the
  source → target transformation.
* Area calculations must use a projected CRS (never geographic degrees).
* All clipping uses the shared DC boundary loaded via get_dc_boundary().
* Geometry validity is checked before expensive operations.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional, Union

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterstats
from pyproj import CRS, Transformer
from shapely.validation import make_valid

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Coordinate reference system constants
# ---------------------------------------------------------------------------

# WGS-84 geographic – used for data export (Leaflet / web mapping)
WGS84 = "EPSG:4326"

# Maryland State Plane (NAD83, metres) – best for DC-area area/distance work
MD_STATEPLANE = "EPSG:26985"

# DC standard projected CRS for local analysis (same as above)
DC_CRS = MD_STATEPLANE

# USGS Albers Equal Area (NAD83) – used for national datasets (NHD, NLCD)
ALBERS = "EPSG:5070"

DC_BOUNDARY_PATH = Path(__file__).resolve().parents[2] / "data" / "processed" / "dc_boundary.gpkg"


# ---------------------------------------------------------------------------
# CRS helpers
# ---------------------------------------------------------------------------

def reproject(
    gdf: gpd.GeoDataFrame,
    target_crs: str = DC_CRS,
    *,
    source_label: str = "",
) -> gpd.GeoDataFrame:
    """Reproject *gdf* to *target_crs*, logging the transformation."""
    if gdf.crs is None:
        raise ValueError("GeoDataFrame has no CRS set; cannot reproject.")
    src = gdf.crs.to_string()
    if gdf.crs == CRS.from_user_input(target_crs):
        logger.debug("Already in target CRS %s, skipping reproject.", target_crs)
        return gdf
    logger.info("%sReprojecting %s → %s", f"[{source_label}] " if source_label else "", src, target_crs)
    return gdf.to_crs(target_crs)


def set_crs_if_missing(gdf: gpd.GeoDataFrame, crs: str) -> gpd.GeoDataFrame:
    """Assign *crs* to *gdf* only if it currently lacks one (no reprojection)."""
    if gdf.crs is None:
        logger.warning("No CRS found; assigning %s without reprojecting.", crs)
        gdf = gdf.set_crs(crs)
    return gdf


# ---------------------------------------------------------------------------
# Boundary loading
# ---------------------------------------------------------------------------

def get_dc_boundary(crs: str = DC_CRS) -> gpd.GeoDataFrame:
    """Return the DC municipal boundary in *crs*.

    Falls back to downloading from DC Open Data if the processed file is
    missing.
    """
    if DC_BOUNDARY_PATH.exists():
        gdf = gpd.read_file(DC_BOUNDARY_PATH)
        return reproject(gdf, crs, source_label="dc_boundary")

    logger.warning("DC boundary not found at %s; attempting live download.", DC_BOUNDARY_PATH)
    url = (
        "https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/"
        "Administrative_Other_Boundaries_WebMercator/MapServer/1/query"
        "?where=1%3D1&outFields=*&f=geojson"
    )
    import requests
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    gdf = gpd.GeoDataFrame.from_features(r.json()["features"], crs=WGS84)
    gdf = reproject(gdf, crs, source_label="dc_boundary (downloaded)")
    DC_BOUNDARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(DC_BOUNDARY_PATH, driver="GPKG")
    logger.info("Saved DC boundary to %s", DC_BOUNDARY_PATH)
    return gdf


# ---------------------------------------------------------------------------
# Geometry operations
# ---------------------------------------------------------------------------

def clip_to_dc(
    gdf: gpd.GeoDataFrame,
    *,
    boundary: Optional[gpd.GeoDataFrame] = None,
) -> gpd.GeoDataFrame:
    """Clip *gdf* to the DC boundary.

    Both datasets are projected to DC_CRS before clipping so the result
    is in a consistent projected system.
    """
    if boundary is None:
        boundary = get_dc_boundary(crs=DC_CRS)
    gdf = reproject(gdf, DC_CRS)
    result = gpd.clip(gdf, boundary)
    logger.info("Clip result: %d → %d features", len(gdf), len(result))
    return result


def validate_and_fix(gdf: gpd.GeoDataFrame, *, label: str = "") -> gpd.GeoDataFrame:
    """Check geometry validity and repair with make_valid if needed."""
    invalid = (~gdf.geometry.is_valid).sum()
    null_geom = gdf.geometry.isna().sum()
    prefix = f"[{label}] " if label else ""
    if null_geom:
        logger.warning("%s%d null geometries dropped.", prefix, null_geom)
        gdf = gdf[gdf.geometry.notna()].copy()
    if invalid:
        logger.warning("%s%d invalid geometries – repairing.", prefix, invalid)
        gdf = gdf.copy()
        mask = ~gdf.geometry.is_valid
        gdf.loc[mask, "geometry"] = gdf.loc[mask, "geometry"].apply(make_valid)
    return gdf


def calculate_area_km2(gdf: gpd.GeoDataFrame, col: str = "area_km2") -> gpd.GeoDataFrame:
    """Add *col* (area in km²) using the GeoDataFrame's current CRS.

    Raises ValueError if the CRS is geographic (degrees).
    """
    if gdf.crs is None or gdf.crs.is_geographic:
        raise ValueError(
            f"Cannot calculate area in geographic CRS ({gdf.crs}). "
            "Reproject to a projected CRS first."
        )
    gdf = gdf.copy()
    gdf[col] = gdf.geometry.area / 1e6
    return gdf


# ---------------------------------------------------------------------------
# Spatial aggregation
# ---------------------------------------------------------------------------

def zonal_vector_stats(
    zones: gpd.GeoDataFrame,
    values: gpd.GeoDataFrame,
    *,
    zone_id_col: str,
    value_col: str,
    stat: str = "sum",
    output_col: Optional[str] = None,
) -> pd.DataFrame:
    """Intersect *values* polygons with *zones* and aggregate *value_col*.

    Uses area-weighted aggregation when stat='area_weighted_mean'.

    Parameters
    ----------
    zones:
        Polygon GeoDataFrame defining aggregation units (e.g. watersheds).
    values:
        Polygon GeoDataFrame with numeric attribute to aggregate.
    zone_id_col:
        Column in *zones* used as the group-by key.
    value_col:
        Numeric column in *values* to aggregate.
    stat:
        'sum', 'mean', 'area_weighted_mean', or 'area'.
    output_col:
        Output column name; defaults to f"{value_col}_{stat}".
    """
    if output_col is None:
        output_col = f"{value_col}_{stat}"

    zones = reproject(zones, DC_CRS)
    values = reproject(values, DC_CRS)

    intersection = gpd.overlay(zones[[zone_id_col, "geometry"]], values[[value_col, "geometry"]], how="intersection")
    intersection["_piece_area"] = intersection.geometry.area

    if stat == "sum":
        result = (
            intersection.groupby(zone_id_col)
            .apply(lambda g: (g[value_col] * g["_piece_area"]).sum() / 1e6, include_groups=False)
            .rename(output_col)
            .reset_index()
        )
    elif stat == "area":
        result = (
            intersection.groupby(zone_id_col)["_piece_area"]
            .sum()
            .rename(output_col)
            .reset_index()
        )
        result[output_col] = result[output_col] / 1e6
    elif stat in ("mean", "area_weighted_mean"):
        def _aw_mean(g: pd.DataFrame) -> float:
            total = g["_piece_area"].sum()
            return float((g[value_col] * g["_piece_area"]).sum() / total) if total else np.nan

        result = (
            intersection.groupby(zone_id_col)
            .apply(_aw_mean, include_groups=False)
            .rename(output_col)
            .reset_index()
        )
    else:
        raise ValueError(f"Unknown stat: {stat!r}")

    return result


def zonal_raster_stats(
    zones: gpd.GeoDataFrame,
    raster_path: Union[str, Path],
    *,
    stats: list = None,
    nodata: Optional[float] = None,
    all_touched: bool = False,
) -> gpd.GeoDataFrame:
    """Compute raster zonal statistics for each polygon in *zones*.

    Reprojects zones to the raster's CRS before computing statistics.

    Parameters
    ----------
    zones:
        Polygon GeoDataFrame.
    raster_path:
        Path to a GeoTIFF or similar raster.
    stats:
        List of rasterstats stat names; defaults to ['min','max','mean','sum','count'].
    nodata:
        Override raster nodata value.
    all_touched:
        If True, include all pixels touched by the polygon.

    Returns
    -------
    Original *zones* GeoDataFrame with new stat columns appended.
    """
    if stats is None:
        stats = ["min", "max", "mean", "sum", "count"]

    with rasterio.open(raster_path) as ds:
        raster_crs = ds.crs.to_string()
        nd = nodata if nodata is not None else ds.nodata

    zones_reproj = reproject(zones, raster_crs)
    zs = rasterstats.zonal_stats(
        zones_reproj,
        str(raster_path),
        stats=stats,
        nodata=nd,
        all_touched=all_touched,
        geojson_out=False,
    )
    result = zones.copy()
    for stat_name in stats:
        result[stat_name] = [z.get(stat_name) for z in zs]
    return result


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------

def to_wgs84(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Reproject *gdf* to WGS-84 for web / GeoJSON export."""
    return reproject(gdf, WGS84)


def save_gpkg(gdf: gpd.GeoDataFrame, path: Union[str, Path], layer: str = "layer") -> Path:
    """Save *gdf* to a GeoPackage layer."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(path, layer=layer, driver="GPKG")
    logger.info("Saved GPKG: %s / %s  (%d features)", path.name, layer, len(gdf))
    return path


def save_geojson(gdf: gpd.GeoDataFrame, path: Union[str, Path]) -> Path:
    """Save *gdf* (reprojected to WGS-84) as GeoJSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    to_wgs84(gdf).to_file(path, driver="GeoJSON")
    logger.info("Saved GeoJSON: %s  (%d features)", path.name, len(gdf))
    return path
