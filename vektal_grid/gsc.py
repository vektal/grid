"""In-memory Google Search Console export parser (Option A: never persists raw export)."""

from __future__ import annotations

import csv
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path


MAX_ZIP_ENTRIES = 500
MAX_ZIP_UNCOMPRESSED_BYTES = 50 * 1024 * 1024


def _validate_zip_members(zf: zipfile.ZipFile) -> None:
    """Reject zip-slip paths and zip-bomb entry/size limits."""
    infos = zf.infolist()
    if len(infos) > MAX_ZIP_ENTRIES:
        raise ValueError(
            f"GSC export zip has too many entries ({len(infos)} > {MAX_ZIP_ENTRIES})"
        )
    total_size = 0
    for info in infos:
        name = info.filename or ""
        normalized = name.replace("\\", "/")
        if (
            not normalized
            or normalized.startswith("/")
            or re.match(r"^[A-Za-z]:", normalized)
            or any(part == ".." for part in normalized.split("/"))
            or "\x00" in normalized
        ):
            raise ValueError(f"Unsafe zip member path rejected: {name!r}")
        total_size += int(info.file_size or 0)
        if total_size > MAX_ZIP_UNCOMPRESSED_BYTES:
            raise ValueError(
                f"GSC export zip exceeds {MAX_ZIP_UNCOMPRESSED_BYTES} uncompressed bytes"
            )

GSC_EXPORT_GUIDE = """How to export your Google Search Console queries (30 seconds):
  1. Open https://search.google.com/search-console and select your property.
  2. Click Performance -> Search results (set Date to Last 3 or 6 months).
  3. Click Export (top right) -> Download CSV (saves a .zip containing Queries.csv).
  4. Re-run with: --gsc-export /path/to/export.zip  (parsed in memory only, never uploaded).
"""


@dataclass(frozen=True)
class GscQuery:
    query: str
    clicks: int
    impressions: int
    ctr: float
    position: float


def _parse_int(val: str) -> int:
    cleaned = (val or "0").replace(",", "").replace(" ", "").strip()
    try:
        return int(float(cleaned))
    except ValueError:
        return 0


def _parse_float(val: str) -> float:
    cleaned = (val or "0").replace("%", "").replace(",", ".").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _read_csv_text(text: str) -> list[GscQuery]:
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        return []
    fields = {f.lower().strip(): f for f in reader.fieldnames}
    q_col = (
        fields.get("top queries")
        or fields.get("query")
        or fields.get("queries")
        or fields.get("suchanfragen")
        or fields.get("häufigste suchanfragen")
        or reader.fieldnames[0]
    )
    clicks_col = fields.get("clicks") or fields.get("klicks")
    imp_col = fields.get("impressions") or fields.get("impressionen")
    ctr_col = fields.get("ctr")
    pos_col = fields.get("position")

    rows: list[GscQuery] = []
    for row in reader:
        q = (row.get(q_col) or "").strip()
        if not q:
            continue
        rows.append(
            GscQuery(
                query=q,
                clicks=_parse_int(row.get(clicks_col, "0")) if clicks_col else 0,
                impressions=_parse_int(row.get(imp_col, "0")) if imp_col else 0,
                ctr=_parse_float(row.get(ctr_col, "0")) if ctr_col else 0.0,
                position=_parse_float(row.get(pos_col, "0")) if pos_col else 0.0,
            )
        )
    rows.sort(key=lambda r: (r.impressions, r.clicks), reverse=True)
    return rows


def parse_gsc_export(path: str | Path, brand_name: str = "", limit: int = 30) -> dict:
    """Parse a GSC .zip or Queries.csv strictly in memory; return aggregated non-branded terms only."""
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"GSC export not found: {p}")

    text = ""
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p, "r") as zf:
            _validate_zip_members(zf)
            names = zf.namelist()
            target = next(
                (n for n in names if "quer" in n.lower() or "suchanfrag" in n.lower()),
                next((n for n in names if n.lower().endswith(".csv")), None),
            )
            if not target:
                raise ValueError("No Queries CSV found inside GSC export zip.")
            with zf.open(target) as member:
                raw = member.read(MAX_ZIP_UNCOMPRESSED_BYTES + 1)
            if len(raw) > MAX_ZIP_UNCOMPRESSED_BYTES:
                raise ValueError(
                    f"GSC export zip exceeds {MAX_ZIP_UNCOMPRESSED_BYTES} uncompressed bytes"
                )
            text = raw.decode("utf-8", errors="replace")
    else:
        text = p.read_text(encoding="utf-8", errors="replace")

    all_rows = _read_csv_text(text)
    brand_lc = (brand_name or "").strip().lower()
    non_branded = [
        r for r in all_rows if not (brand_lc and len(brand_lc) >= 3 and brand_lc in r.query.lower())
    ]
    top = non_branded[:limit]
    return {
        "parsed_in_memory": True,
        "raw_persisted": False,
        "total_queries_seen": len(all_rows),
        "non_branded_selected": len(top),
        "top_queries": [
            {"query": r.query, "impressions": r.impressions, "clicks": r.clicks, "position": r.position}
            for r in top
        ],
    }
