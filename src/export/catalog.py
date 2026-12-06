"""
export/catalog.py
-----------------
Dataset catalog management.

Maintains data/metadata/dataset_catalog.json as the single source of truth
for every dataset considered for the project.  Human-readable summaries are
written to docs/dataset_catalog.md.

Status values
-------------
1  Downloaded and validated
2  Downloaded but not fully validated
3  Accessible through a live service
4  Identified but not acquired
5  Unavailable or restricted
6  Not recommended for the project
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

CATALOG_JSON = Path(__file__).resolve().parents[2] / "data" / "metadata" / "dataset_catalog.json"
CATALOG_MD = Path(__file__).resolve().parents[2] / "docs" / "dataset_catalog.md"

STATUS_LABELS = {
    1: "Downloaded and validated",
    2: "Downloaded but not fully validated",
    3: "Accessible through a live service",
    4: "Identified but not acquired",
    5: "Unavailable or restricted",
    6: "Not recommended for the project",
}


def load_catalog() -> list:
    if CATALOG_JSON.exists():
        with open(CATALOG_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_catalog(entries: list) -> None:
    CATALOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(CATALOG_JSON, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    _write_markdown(entries)


def upsert_entry(entry: dict) -> None:
    """Add or replace a catalog entry identified by *entry['dataset_id']*."""
    entries = load_catalog()
    entry.setdefault("updated_at", datetime.now(timezone.utc).isoformat())
    ids = [e.get("dataset_id") for e in entries]
    if entry.get("dataset_id") in ids:
        idx = ids.index(entry["dataset_id"])
        entries[idx] = entry
    else:
        entries.append(entry)
    save_catalog(entries)
    logger.info("Catalog updated: %s", entry.get("dataset_id"))


def _write_markdown(entries: list) -> None:
    CATALOG_MD.parent.mkdir(parents=True, exist_ok=True)
    sections: dict = {}
    for e in entries:
        theme = e.get("theme", "Other")
        sections.setdefault(theme, []).append(e)

    lines = [
        "# The Invisible River — Dataset Catalog",
        "",
        f"*Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*",
        f"*Total datasets: {len(entries)}*",
        "",
    ]

    for theme, theme_entries in sorted(sections.items()):
        lines += [f"## {theme}", ""]
        for e in sorted(theme_entries, key=lambda x: x.get("name", "")):
            status_code = e.get("acquisition_status", 0)
            status_label = STATUS_LABELS.get(status_code, f"Status {status_code}")
            lines += [
                f"### {e.get('name', e.get('dataset_id', 'Unknown'))}",
                "",
                f"- **Agency**: {e.get('agency', '—')}",
                f"- **Status**: {status_code} — {status_label}",
                f"- **Format**: {e.get('format', '—')}",
                f"- **CRS**: {e.get('crs', '—')}",
                f"- **Coverage**: {e.get('coverage', '—')}",
                f"- **Vintage**: {e.get('data_vintage', '—')}",
                f"- **Source URL**: {e.get('source_url', '—')}",
                f"- **Local path**: `{e.get('local_path', '—')}`",
                f"- **Intended use**: {e.get('intended_use', '—')}",
                f"- **Limitations**: {e.get('limitations', '—')}",
                f"- **Leaflet suitable**: {e.get('leaflet_suitable', '—')}",
                f"- **QGIS suitable**: {e.get('qgis_suitable', '—')}",
                "",
            ]

    with open(CATALOG_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    logger.info("Wrote catalog markdown: %s", CATALOG_MD)
