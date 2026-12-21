"""NOAA GOES-19 GLM L2 LCFA: conteo de flashes por ubicación en ventanas de 15 minutos.

Fuente: https://registry.opendata.aws/noaa-goes/ (bucket público noaa-goes19, sin credenciales).
Los conteos son datos derivados de NOAA, no datos NOAA inalterados. La ausencia de flashes
nunca reduce el índice (CLAUDE.md §1.2): aquí solo se cuentan.
"""
from __future__ import annotations

import io
import math
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta

import h5py
import httpx
import numpy as np

from .http import get

BUCKET_URL = "https://noaa-goes19.s3.amazonaws.com"
PRODUCT = "GLM-L2-LCFA"
WINDOW = timedelta(minutes=15)
FILE_PERIOD_S = 20                       # un archivo cada 20 s (verificado 2026-12-21)
FILES_PER_WINDOW = int(WINDOW.total_seconds() // FILE_PERIOD_S)
RADIUS_KM = 30.0                         # radio de conteo alrededor de cada ubicación (parámetro del sistema)
_S3NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
_START_RE = re.compile(r"_s(\d{4})(\d{3})(\d{2})(\d{2})(\d{2})(\d)_")


def file_start(key: str) -> datetime:
    m = _START_RE.search(key)
    if not m:
        raise ValueError(f"Nombre GLM inesperado: {key}")
    y, doy, hh, mm, ss, tenth = (int(g) for g in m.groups())
    return datetime(y, 1, 1, hh, mm, ss, tenth * 100_000, tzinfo=UTC) + timedelta(days=doy - 1)


def hour_prefix(t: datetime) -> str:
    return f"{PRODUCT}/{t:%Y}/{t.timetuple().tm_yday:03d}/{t:%H}/"


def list_keys(c: httpx.Client, prefix: str) -> list[str]:
    keys: list[str] = []
    token = None
    while True:
        params = {"list-type": "2", "prefix": prefix}
        if token:
            params["continuation-token"] = token
        root = ET.fromstring(get(c, BUCKET_URL + "/", params=params).content)
        keys += [e.text for e in root.iter(f"{_S3NS}Key") if e.text]
        trunc = root.find(f"{_S3NS}IsTruncated")
        nxt = root.find(f"{_S3NS}NextContinuationToken")
        if trunc is not None and trunc.text == "true" and nxt is not None:
            token = nxt.text
        else:
            return keys


def _var(f: h5py.File, name: str) -> np.ndarray:
    d = f[name]
    a = d[:].astype("float64")
    fill = d.attrs.get("_FillValue")
    if fill is not None:
        a = np.where(d[:] == np.asarray(fill).item(), np.nan, a)
    a = a * float(np.asarray(d.attrs.get("scale_factor", 1.0)).item()) + float(
        np.asarray(d.attrs.get("add_offset", 0.0)).item())
    return a


def read_flashes(content: bytes) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve lat/lon de los flashes con flash_quality_flag == 0 (buena calidad)."""
    with h5py.File(io.BytesIO(content), "r") as f:
        if "flash_lat" not in f or f["flash_lat"].shape[0] == 0:
            return np.array([]), np.array([])
        lat, lon = _var(f, "flash_lat"), _var(f, "flash_lon")
        q = f["flash_quality_flag"][:] if "flash_quality_flag" in f else np.zeros(lat.shape)
        ok = (q == 0) & np.isfinite(lat) & np.isfinite(lon)
        return lat[ok], lon[ok]


def haversine_km(lat1: float, lon1: float, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    p1, p2 = math.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(lon2) - math.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + math.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def window_bounds(now: datetime, back: int) -> list[tuple[datetime, datetime]]:
    """Ventanas completas de 15 min terminadas antes de `now`, las `back` más recientes."""
    end = now.replace(second=0, microsecond=0)
    end -= timedelta(minutes=end.minute % 15)
    return [(end - WINDOW * (i + 1), end - WINDOW * i) for i in range(back)][::-1]


def count_window(c: httpx.Client, locs: list[dict], start: datetime, end: datetime) -> list[dict]:
    keys = []
    for prefix in {hour_prefix(start), hour_prefix(end - timedelta(seconds=1))}:
        keys += [k for k in list_keys(c, prefix) if start <= file_start(k) < end]
    counts = {l["id"]: 0 for l in locs}
    for k in sorted(keys):
        lat, lon = read_flashes(get(c, f"{BUCKET_URL}/{k}").content)
        if lat.size == 0:
            continue
        for l in locs:
            counts[l["id"]] += int((haversine_km(l["lat"], l["lon"], lat, lon) <= RADIUS_KM).sum())
    prefix_url = f"{BUCKET_URL}/{hour_prefix(start)}"
    return [{
        "location_id": l["id"], "window_start": start.isoformat(), "window_end": end.isoformat(),
        "radius_km": RADIUS_KM, "flash_count": counts[l["id"]], "files_expected": FILES_PER_WINDOW,
        "files_read": len(keys), "source_id": "goes19_glm", "source_url": prefix_url,
    } for l in locs]


def ingest(db, c: httpx.Client, result, now: datetime | None = None, back: int = 2) -> None:
    now = now or datetime.now(UTC)
    locs = db.select("locations_v", {"select": "id,lat,lon", "active": "is.true", "order": "id"})
    for start, end in window_bounds(now, back):
        rows = count_window(c, locs, start, end)
        db.upsert("lightning_counts", rows, "location_id,window_start,radius_km")
        result.rows_written += len(rows)
        files = rows[0]["files_read"] if rows else 0
        if files < FILES_PER_WINDOW:
            result.notes.append(f"ventana {start:%H:%M}Z: {files}/{FILES_PER_WINDOW} archivos")
        if files:
            result.latest_data_time = end
