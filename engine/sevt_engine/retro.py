"""Retroanálisis del ICF con ERA5 (sección 10 del requerimiento).

Muestra:
  - Eventos: catálogo Bastías-Curivil et al. filtrado (catalog.py). Hora ERA5 = hora UTC del evento redondeada a la
    hora más cercana (ERA5 es horario; no se interpola).
  - Días sin evento: por cada evento, `nulls_per_event` fechas al azar (semilla fija) en el mismo punto y la misma hora
    UTC, en un año distinto, dentro de ±15 días del día del año del evento (misma estación), sin ningún registro del
    catálogo completo a menos de 3 días.
Para cada muestra: perfil ERA5 en t (37 niveles) y superficie en t−3 h, t y t+3 h (señal frontal).
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from . import catalog, era5, icf, metrics, params

NULL_WINDOW_DAYS = 15
NULL_EXCLUSION_DAYS = 3


@dataclass
class Sample:
    sid: str
    is_event: bool
    uid: str | None
    kind: str
    reliability: str
    lat: float
    lon: float
    t: datetime
    reliability_origin: str = "automatica"   # automatica | manual (docs/validation/catalog_review.csv)


def round_hour(t: datetime) -> datetime:
    return (t + timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)


def all_catalog_dates(path: Path) -> list[datetime]:
    import openpyxl
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True)["Final_Table"]
    rows = list(ws.iter_rows(values_only=True))
    i = [str(h) for h in rows[0]].index("Date (Gregorian Calendar)")
    return [r[i].replace(tzinfo=UTC) for r in rows[1:] if isinstance(r[i], datetime)]


def build_samples(events: list[catalog.Event], busy: list[datetime], *, nulls_per_event: int, seed: int,
                  last_valid: datetime) -> list[Sample]:
    rng = random.Random(seed)
    busy_days = {d.date() for d in busy}
    samples = [Sample(f"E-{e.uid}", True, e.uid, e.kind, e.reliability, e.lat, e.lon, round_hour(e.time_utc),
                      e.reliability_origin)
               for e in events if round_hour(e.time_utc) + timedelta(hours=3) <= last_valid]
    years = list(range(catalog.MIN_YEAR, last_valid.year + 1))
    for s in list(samples):
        made, tries = 0, 0
        while made < nulls_per_event and tries < 1000:
            tries += 1
            y = rng.choice(years)
            if y == s.t.year:
                continue
            try:
                base = s.t.replace(year=y)
            except ValueError:  # 29 de febrero
                continue
            cand = base + timedelta(days=rng.randint(-NULL_WINDOW_DAYS, NULL_WINDOW_DAYS))
            if cand + timedelta(hours=3) > last_valid:
                continue
            if any((cand.date() + timedelta(days=k)) in busy_days
                   for k in range(-NULL_EXCLUSION_DAYS, NULL_EXCLUSION_DAYS + 1)):
                continue
            made += 1
            samples.append(Sample(f"N-{s.uid}-{made}", False, None, "sin_evento", "-", s.lat, s.lon, cand))
    return samples


def evaluate_sample(s: Sample, recs: dict[str, dict], cfg: dict) -> dict:
    """recs: registros ERA5 en t−3, t, t+3 (claves 'm3', 't', 'p3')."""
    out = {"sid": s.sid, "is_event": int(s.is_event), "uid": s.uid or "", "kind": s.kind,
           "reliability": s.reliability, "reliability_origin": s.reliability_origin if s.is_event else "",
           "grid_lat": recs["t"]["grid_lat"], "grid_lon": recs["t"]["grid_lon"]}
    try:
        prof = params.build_profile(**era5.to_profile_inputs(recs["t"]))
        res = params.compute(prof)
        vals = dict(res.values)
        out["levels_below_1km"] = res.levels_below_1km
    except ValueError as e:
        vals = {}
        out["error"] = str(e)
    ts = [int((s.t + timedelta(hours=h)).timestamp()) for h in (-3, 0, 3)]
    mslp = [recs[k]["mean_sea_level_pressure"] / 100 for k in ("m3", "t", "p3")]
    t2m = [recs[k]["2m_temperature"] - 273.15 for k in ("m3", "t", "p3")]
    import math
    wdir = [math.degrees(math.atan2(-recs[k]["10m_u_component_of_wind"], -recs[k]["10m_v_component_of_wind"])) % 360
            for k in ("m3", "t", "p3")]
    vals["frontal_signal"] = icf.frontal_signal(ts, 1, mslp, t2m, wdir, cfg)
    ev = icf.evaluate(vals, cfg)
    reg = {g["regime"]: g for g in ev["regimes"]}
    out.update({"status": ev["status"], "icf": ev["icf"], "regime": ev["regime"],
                "icf_A": reg["A"]["icf"], "icf_B": reg["B"]["icf"]})
    for k in ("mlcape", "mucape", "mlcin", "mllcl_m", "srh0500", "srh01", "bwd06_ms", "ebsmu_ms", "sherbe",
              "stp_marin", "frontal_signal"):
        out[k] = vals.get(k)
    return out


AGG_MAX = ("icf", "icf_A", "icf_B", "mlcape", "mucape", "bwd06_ms", "ebsmu_ms", "sherbe", "frontal_signal")
AGG_MIN = ("srh0500", "srh01", "stp_marin", "mllcl_m")


def offsets(neighborhood: int) -> list[tuple[int, int]]:
    """Desplazamientos de grilla (0,25°) del dominio: 0 → solo el punto; 1 → 3×3 = 0,5° × 0,5° (Marín et al. 2024)."""
    r = range(-neighborhood, neighborhood + 1)
    return [(di, dj) for di in r for dj in r]


def aggregate(parts: list[dict]) -> dict:
    """Máximo (o mínimo, para SRH/STP/LCL, que son favorables cuanto más negativos o bajos) en el dominio.
    Cada parámetro se agrega por separado, como en Marín et al. (2024): no provienen necesariamente del mismo punto."""
    out = dict(parts[0])
    for k in AGG_MAX + AGG_MIN:
        vals = [q[k] for q in parts if q.get(k) is not None]
        out[k] = (max(vals) if k in AGG_MAX else min(vals)) if vals else None
    best = max((q for q in parts if q.get("icf") is not None), key=lambda q: q["icf"], default=None)
    out["regime"] = best["regime"] if best else None
    out["status"] = "ok" if best else "datos_insuficientes"
    out["levels_below_1km"] = min(q.get("levels_below_1km") or 0 for q in parts)
    return out


def run(catalog_path: Path, cache: Path, out_dir: Path, *, seed: int, nulls_per_event: int, workers: int,
        neighborhood: int = 0) -> dict:
    cfg = icf.load_config()
    reader = era5.Era5Reader(cache_dir=cache)
    last_valid = datetime.fromisoformat(reader.valid_time_stop_era5t).replace(tzinfo=UTC)
    events, excluded = catalog.load(catalog_path)
    samples = build_samples(events, all_catalog_dates(catalog_path), nulls_per_event=nulls_per_event, seed=seed,
                            last_valid=last_valid)
    # Agrupar por hora para descargar cada campo global una sola vez.
    need: dict[tuple[datetime, bool], list[tuple[str, float, float]]] = {}
    offs = offsets(neighborhood)
    pid = lambda s, o: s.sid if o == (0, 0) else f"{s.sid}@{o[0]:+d}{o[1]:+d}"  # noqa: E731
    for s in samples:
        for o in offs:
            lat, lon = s.lat - 0.25 * o[0], s.lon + 0.25 * o[1]
            need.setdefault((s.t, True), []).append((pid(s, o), lat, lon))
            for h in (-3, 3):
                need.setdefault((s.t + timedelta(hours=h), False), []).append((pid(s, o), lat, lon))
    got: dict[tuple[datetime, bool], dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(reader.points, t, pts, levels=lv): (t, lv) for (t, lv), pts in need.items()}
        for n, f in enumerate(as_completed(futs), 1):
            got[futs[f]] = f.result()
            if n % 20 == 0:
                print(f"{n}/{len(futs)} horas ERA5", file=sys.stderr, flush=True)
    rows = []
    for s in samples:
        parts = []
        for o in offs:
            k = pid(s, o)
            recs = {"t": got[(s.t, True)][k], "m3": got[(s.t - timedelta(hours=3), False)][k],
                    "p3": got[(s.t + timedelta(hours=3), False)][k]}
            parts.append(evaluate_sample(s, recs, cfg))
        rows.append(aggregate(parts) if len(parts) > 1 else parts[0])
    out_dir.mkdir(parents=True, exist_ok=True)
    pub = [{k: v for k, v in r.items() if k not in ("grid_lat", "grid_lon")} for r in rows]
    with open(out_dir / "retro_samples.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pub[0].keys()) + ["error"], extrasaction="ignore")
        w.writeheader()
        w.writerows(pub)
    summary = metrics.summarize(rows)
    summary["muestra"] = {"eventos": sum(s.is_event for s in samples),
                          "dias_sin_evento": sum(not s.is_event for s in samples),
                          "excluidos": excluded, "semilla": seed, "nulos_por_evento": nulls_per_event,
                          "era5_valid_time_stop": reader.valid_time_stop,
                          "era5_valid_time_stop_era5t": reader.valid_time_stop_era5t,
                          "vecindad": f"{2 * neighborhood + 1}×{2 * neighborhood + 1} puntos "
                                      "(máximo/mínimo por parámetro)",
                          "confiabilidad_manual": sum(e.reliability_origin == "manual" for e in events),
                          "config": cfg["version"], "params": params.ALGORITHM_VERSION,
                          "generado": datetime.now(UTC).isoformat()}
    (out_dir / "retro_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
    # Detalle con fechas y coordenadas: solo local (contiene datos del catálogo sin licencia declarada).
    (cache / f"retro_detail_n{neighborhood}.json").write_text(json.dumps(
        [{**asdict(s), **r} for s, r in zip(samples, rows, strict=True)], default=str, ensure_ascii=False))
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Retroanálisis del ICF con ERA5")
    ap.add_argument("--catalog", type=Path, required=True, help=f"xlsx descargado de {catalog.FILE_URL}")
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("../docs/validation"))
    ap.add_argument("--seed", type=int, default=20261221)
    ap.add_argument("--nulls-per-event", type=int, default=2)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--neighborhood", type=int, default=0, help="0: punto más cercano; 1: 3×3 (0,5°)")
    a = ap.parse_args(argv)
    s = run(a.catalog, a.cache, a.out, seed=a.seed, nulls_per_event=a.nulls_per_event, workers=a.workers,
            neighborhood=a.neighborhood)
    print(json.dumps({k: v for k, v in s.items() if k != "muestra"}, ensure_ascii=False, indent=1)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
