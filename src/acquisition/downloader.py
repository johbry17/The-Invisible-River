"""
acquisition/downloader.py
-------------------------
Reusable utilities for downloading files and querying remote services.
All downloads log their source URL, acquisition timestamp, and file size
to data/metadata/acquisition_log.json so the provenance chain is preserved.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests
from tqdm import tqdm

LOG_PATH = Path(__file__).resolve().parents[2] / "data" / "metadata" / "acquisition_log.json"
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_log() -> list:
    if LOG_PATH.exists():
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def _save_log(entries: list) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def _md5(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def _record(
    *,
    name: str,
    url: str,
    dest: Path,
    agency: str = "",
    notes: str = "",
) -> None:
    """Append an acquisition record to the log."""
    entries = _load_log()
    entries.append(
        {
            "name": name,
            "agency": agency,
            "url": url,
            "local_path": str(dest),
            "file_size_mb": round(dest.stat().st_size / 1e6, 3) if dest.exists() else None,
            "md5": _md5(dest) if dest.exists() else None,
            "acquired_at": datetime.now(timezone.utc).isoformat(),
            "notes": notes,
        }
    )
    _save_log(entries)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def download_file(
    url: str,
    dest: Path,
    *,
    name: str = "",
    agency: str = "",
    notes: str = "",
    chunk_size: int = 1 << 16,
    skip_if_exists: bool = True,
    timeout: int = 60,
) -> Path:
    """Download a file from *url* to *dest*, streaming with a progress bar.

    Parameters
    ----------
    url:
        Remote URL to download.
    dest:
        Local destination path (file, not directory).
    name:
        Human-readable dataset name for the acquisition log.
    agency:
        Source agency / organisation.
    notes:
        Free-text provenance notes.
    skip_if_exists:
        Skip download if *dest* already exists. The acquisition log entry is
        still written so provenance is recorded.
    timeout:
        HTTP request timeout in seconds.

    Returns
    -------
    Path to the downloaded file.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if skip_if_exists and dest.exists():
        logger.info("Already present, skipping download: %s", dest)
        return dest

    logger.info("Downloading %s → %s", url, dest)
    headers = {"User-Agent": "invisible-river-research/1.0 (academic project)"}

    try:
        with requests.get(url, stream=True, timeout=timeout, headers=headers) as r:
            r.raise_for_status()
            total = int(r.headers.get("content-length", 0)) or None
            with open(dest, "wb") as f, tqdm(
                total=total,
                unit="B",
                unit_scale=True,
                desc=dest.name,
                leave=False,
            ) as bar:
                for chunk in r.iter_content(chunk_size=chunk_size):
                    f.write(chunk)
                    bar.update(len(chunk))
    except requests.RequestException as exc:
        logger.error("Download failed for %s: %s", url, exc)
        raise

    _record(name=name or dest.name, url=url, dest=dest, agency=agency, notes=notes)
    logger.info("Saved %s (%.2f MB)", dest.name, dest.stat().st_size / 1e6)
    return dest


def extract_zip(zip_path: Path, extract_dir: Path, *, remove_zip: bool = False) -> Path:
    """Extract a ZIP archive and optionally delete it afterward."""
    zip_path, extract_dir = Path(zip_path), Path(extract_dir)
    extract_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Extracting %s → %s", zip_path.name, extract_dir)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    if remove_zip:
        zip_path.unlink()
    return extract_dir


def fetch_arcgis_feature_layer(
    service_url: str,
    *,
    where: str = "1=1",
    out_fields: str = "*",
    out_sr: int = 4326,
    result_offset: int = 0,
    result_record_count: int = 2000,
    timeout: int = 60,
) -> dict:
    """Query an ArcGIS Feature Service layer and return raw GeoJSON dict.

    Handles pagination automatically; iterates until all features are
    retrieved (or the service returns fewer than *result_record_count*).
    """
    base = service_url.rstrip("/")
    if not base.endswith("/query"):
        base = base + "/query"

    params = {
        "where": where,
        "outFields": out_fields,
        "outSR": out_sr,
        "f": "geojson",
        "resultOffset": result_offset,
        "resultRecordCount": result_record_count,
        "returnGeometry": True,
    }

    all_features: list = []
    offset = result_offset

    while True:
        params["resultOffset"] = offset
        logger.debug("Fetching offset=%d from %s", offset, base)
        resp = requests.get(base, params=params, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        features = data.get("features", [])
        all_features.extend(features)
        logger.debug("  Got %d features (total so far: %d)", len(features), len(all_features))
        if len(features) < result_record_count:
            break
        offset += result_record_count
        time.sleep(0.3)  # polite rate-limiting

    return {
        "type": "FeatureCollection",
        "features": all_features,
        "crs": {"type": "name", "properties": {"name": f"EPSG:{out_sr}"}},
    }


def save_geojson(geojson: dict, dest: Path, *, name: str = "", agency: str = "", notes: str = "") -> Path:
    """Write a GeoJSON dict to *dest* and log the acquisition."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(geojson, f)
    _record(name=name or dest.name, url=notes, dest=dest, agency=agency, notes=notes)
    logger.info("Saved GeoJSON %s (%d features)", dest.name, len(geojson.get("features", [])))
    return dest


def check_service(url: str, *, timeout: int = 20) -> dict:
    """Probe a URL and return a summary dict (status, content-type, size hint)."""
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        return {
            "url": url,
            "status_code": r.status_code,
            "content_type": r.headers.get("content-type", ""),
            "content_length_mb": round(int(r.headers.get("content-length", 0)) / 1e6, 2),
            "reachable": r.ok,
        }
    except Exception as exc:
        return {"url": url, "status_code": None, "reachable": False, "error": str(exc)}
