"""Catálogo Bastías-Curivil et al. (figshare, doi:10.6084/m9.figshare.25119566, v5).

El dataset no declara licencia (docs/SOURCES.md §12): el xlsx NO se versiona ni se redistribuye. Se lee desde una
copia local descargada del DOI y solo se publican identificadores (UniqueID) y resultados agregados.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from pathlib import Path

DOI = "https://doi.org/10.6084/m9.figshare.25119566"
FILE_URL = "https://ndownloader.figshare.com/files/56272544"

# Reglas de selección para el retroanálisis (docs/VALIDATION.md §2).
LAT_RANGE = (-44.5, -32.0)        # centro-sur de Chile
MIN_YEAR = 1980                    # decisión: período con asimilación satelital en ERA5
EXCLUDE = {"CL0099": "fecha 2024-05-25 inconsistente con su enlace (publicación 2025-05-25); ver SOURCES.md §12"}
OFFICIAL_OR_SCIENTIFIC = re.compile(r"meteochile\.gob\.cl|senapred\.cl|onemi\.(gov|gob)\.cl|doi\.org|journals\.|"
                                    r"ametsoc|agupubs|wiley|springer|sciencedirect|scielo|repositorio\.", re.I)
AUDIOVISUAL = re.compile(r"youtube\.com|youtu\.be|facebook\.com|twitter\.com|x\.com|instagram\.com|tiktok\.com", re.I)
PRESS = re.compile(r"biobiochile|cooperativa|soychile|emol|24horas|t13|chvnoticias|meganoticias|adnradio|elmostrador|"
                   r"ladiscusion|diariodevaldivia|elperiodico|litoralpress|eldesconcierto|chile\.as\.com|"
                   r"redinformativa|archive\.org", re.I)


@dataclass
class Event:
    uid: str
    lat: float
    lon: float
    time_utc: datetime
    kind: str               # tornado | tromba | tromba_a_tierra | sin_clasificar
    reliability: str        # A | B | C (provisional, regla automática; ver reliability())
    urls: list[str] = field(default_factory=list)
    reliability_origin: str = "automatica"   # automatica | manual (docs/validation/catalog_review.csv)


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def kind_of(tornado, waterspout) -> str:
    t, w = _num(tornado) == 1, _num(waterspout) == 1
    return "tromba_a_tierra" if t and w else "tornado" if t else "tromba" if w else "sin_clasificar"


def reliability(text: str) -> str:
    """Confiabilidad PROVISIONAL (sección 9 del requerimiento) a partir de los dominios citados.
    A: fuente oficial o científica; B: prensa o registro audiovisual enlazado (sin verificación manual del video);
    C: el resto. Requiere revisión manual antes de usarse para calibrar."""
    urls = re.findall(r"https?://\S+", text or "")
    if any(OFFICIAL_OR_SCIENTIFIC.search(u) for u in urls):
        return "A"
    if any(AUDIOVISUAL.search(u) or PRESS.search(u) for u in urls):
        return "B"
    return "C"


def utc_datetime(date_local, hour_local, hour_utc) -> datetime | None:
    """Fecha del catálogo (local) + hora UTC. Si la hora UTC es menor que la local, el evento cruzó la
    medianoche UTC y se suma un día. Solo horas exactas (tipo time); los rangos "19:00-22:00" se excluyen."""
    if not isinstance(hour_utc, time) or not isinstance(date_local, datetime):
        return None
    d = date_local.date()
    if isinstance(hour_local, time) and hour_utc < hour_local:
        d += timedelta(days=1)
    return datetime.combine(d, hour_utc, tzinfo=UTC)


def load(path: Path, *, apply_reviews: bool = True,
         reviews_path: Path | None = None) -> tuple[list[Event], list[tuple[str, str]]]:
    import openpyxl

    from . import catalog_review

    reviews = {}
    if apply_reviews:
        reviews = (catalog_review.load_reviews(reviews_path) if reviews_path
                   else catalog_review.load_reviews())

    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)["Final_Table"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [str(h) for h in rows[0]]
    events, excluded = [], []
    for raw in rows[1:]:
        r = dict(zip(hdr, raw, strict=False))
        uid = r.get("UniqueID")
        if not uid:
            continue
        lat, lon, year = _num(r["Latitude"]), _num(r["Longitude"]), _num(r["Year"])
        if lat is None or lon is None:
            excluded.append((uid, "sin coordenadas numéricas"))
            continue
        if not (LAT_RANGE[0] <= lat <= LAT_RANGE[1]):
            continue  # fuera del dominio de estudio: no se cuenta como exclusión
        if year is None or year < MIN_YEAR:
            excluded.append((uid, f"anterior a {MIN_YEAR}"))
            continue
        if uid in EXCLUDE:
            excluded.append((uid, EXCLUDE[uid]))
            continue
        t = utc_datetime(r["Date (Gregorian Calendar)"], r["Hour (local)"], r["Hour (UTC)"])
        if t is None:
            excluded.append((uid, f"sin hora UTC exacta ({r['Hour (UTC)']!r})"))
            continue
        text = f"{r.get('Sources') or ''} {r.get('Link to Documents') or ''}"
        ev = Event(uid, lat, lon, t, kind_of(r["Tornado"], r["Waterspout"]), reliability(text),
                   re.findall(r"https?://\S+", text))
        rv = reviews.get(uid)
        if rv is not None:
            if rv.grade == "R":
                excluded.append((uid, f"rechazado en revisión manual ({rv.reviewed}): {rv.reason}"))
                continue
            ev.reliability, ev.reliability_origin = rv.grade, "manual"
            if rv.time_utc is not None:
                ev.time_utc = rv.time_utc
            if rv.kind in {"tornado", "tromba", "tromba_a_tierra"}:
                ev.kind = rv.kind
            elif rv.kind:  # ráfaga descendente o convección genérica: no es un evento tornádico
                excluded.append((uid, f"reclasificado como {rv.kind} en revisión manual ({rv.reviewed})"))
                continue
        events.append(ev)
    return events, excluded
