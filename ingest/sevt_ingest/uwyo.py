"""Radiosondeo de la University of Wyoming (OMM 85799, Puerto Montt).

Endpoint verificado el 2026-12-21: https://weather.uwyo.edu/wsgi/sounding?datetime=...&id=85799&type=TEXT:LIST
Se lee la tabla de texto tal como viene (PRES HGHT TEMP DWPT ... DRCT SPED, viento en m/s).
"""
from __future__ import annotations

import html
import re
from datetime import UTC, datetime, timedelta

import httpx

from .http import get

URL = "https://weather.uwyo.edu/wsgi/sounding"
HEADER = ["PRES", "HGHT", "TEMP", "DWPT", "RELH", "MIXR", "DRCT", "SPED", "THTA", "THTE", "THTV"]
_TIME_RE = re.compile(r"Observations for Station (\d+) at (\d{2}) UTC (\d{1,2}) (\w+) (\d{4})")


class NoSounding(LookupError):
    pass


def sounding_url(wmo: str, t: datetime) -> str:
    return f"{URL}?datetime={t:%Y-%m-%d}%20{t:%H}:00:00&id={wmo}&type=TEXT:LIST"


def parse(page: str) -> tuple[datetime, list[dict]]:
    text = html.unescape(re.sub(r"<[^>]+>", "\n", page))
    m = _TIME_RE.search(text)
    if not m:
        raise NoSounding("La página no contiene un sondeo (sin encabezado 'Observations for Station')")
    obs = datetime.strptime(f"{m.group(3)} {m.group(4)} {m.group(5)} {m.group(2)}", "%d %b %Y %H").replace(tzinfo=UTC)
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.split()[:len(HEADER)] == HEADER)
    except StopIteration as e:
        raise NoSounding("Sin tabla PRES/HGHT/TEMP") from e
    levels: dict[float, dict] = {}
    for ln in lines[start + 3:]:
        if not ln.strip():
            if levels:
                break
            continue
        if not re.match(r"^\s*\d", ln):
            break
        # Columnas de ancho fijo (7 caracteres); un campo en blanco es un dato faltante, no se rellena.
        fields = [ln[i:i + 7].strip() for i in range(0, 7 * len(HEADER), 7)]
        vals = {h: (float(f) if f else None) for h, f in zip(HEADER, fields, strict=False)}
        if vals["PRES"] is None:
            continue
        levels.setdefault(vals["PRES"], {
            "pressure_hpa": vals["PRES"], "height_m": vals["HGHT"], "temperature_c": vals["TEMP"],
            "dewpoint_c": vals["DWPT"], "wind_dir_deg": vals["DRCT"], "wind_speed_ms": vals["SPED"],
        })
    if not levels:
        raise NoSounding("Tabla vacía")
    return obs, list(levels.values())


def ingest(db, c: httpx.Client, result, now: datetime | None = None) -> None:
    now = now or datetime.now(UTC)
    stations = db.select("locations_v", {"select": "id,wmo_code", "wmo_code": "eq.85799"})
    for st in stations:
        # Últimos dos días a las 12 y 00 UTC: la latencia de publicación no está garantizada.
        candidates = [(now - timedelta(days=d)).replace(hour=h, minute=0, second=0, microsecond=0)
                      for d in (0, 1) for h in (12, 0)]
        for t in sorted(c_ for c_ in candidates if c_ <= now):
            url = sounding_url(st["wmo_code"], t)
            try:
                obs, levels = parse(get(c, url).text)
            except NoSounding:
                continue
            except httpx.HTTPStatusError as e:
                # UWyo responde 400/404 cuando no existe sondeo para esa hora (observado 2026-12-21, 00Z)
                if e.response.status_code in (400, 404):
                    continue
                raise
            if obs != t:
                continue
            snd = db.upsert("soundings", [{
                "source_id": "uwyo_sounding", "location_id": st["id"], "wmo_code": st["wmo_code"],
                "obs_time": obs.isoformat(), "source_url": url,
            }], "wmo_code,obs_time", returning=True)[0]
            for lv in levels:
                lv["sounding_id"] = snd["id"]
            db.upsert("sounding_levels", levels, "sounding_id,pressure_hpa")
            result.rows_written += 1 + len(levels)
            if result.latest_data_time is None or obs > result.latest_data_time:
                result.latest_data_time = obs
    if result.latest_data_time is None:
        result.notes.append("sin sondeos publicados en las últimas 48 h")
