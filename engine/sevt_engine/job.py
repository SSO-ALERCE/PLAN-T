"""Proceso del motor: última corrida de cada modelo → parámetros derivados + ICF en Supabase.

Se ejecuta en GitHub Actions con la service_role key. Recalcula siempre la corrida más reciente de cada modelo,
porque la dispersión entre modelos (que afecta la confianza) cambia cuando llega una corrida nueva de otro modelo.
Nada se rellena: un perfil que no se puede construir deja el ICF como "datos_insuficientes" con su causa.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from datetime import UTC, datetime

import yaml

from . import icf, params

SOURCE_ID = "open_meteo_forecast"
ENGINE_SOURCE_ID = "sevt_engine"
SURFACE = ("surface_pressure", "temperature_2m", "dew_point_2m", "wind_speed_10m", "wind_direction_10m",
           "pressure_msl")
UNITS = {
    "sbcape": "J/kg", "sbcin": "J/kg", "mlcape": "J/kg", "mlcin": "J/kg", "mucape": "J/kg", "mucin": "J/kg",
    "mllcl_m": "m", "sblcl_m": "m", "lr03_c_km": "°C/km", "lr75_c_km": "°C/km",
    "bwd01_ms": "m/s", "bwd03_ms": "m/s", "bwd06_ms": "m/s", "bunkers_left_u": "m/s", "bunkers_left_v": "m/s",
    "srh0500": "m²/s²", "srh01": "m²/s²", "srh03": "m²/s²", "ebsmu_ms": "m/s", "sherbe": "1", "stp_marin": "1",
    "frontal_signal": "1",
}


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def compute_location(run: dict, profiles: list[dict], surface: list[dict], cfg: dict) -> tuple[list[dict], list[dict]]:
    """Filas de derived_parameters e index_results (sin confianza ni dispersión) para un punto de una corrida.

    profiles: filas de model_profiles; surface: filas de model_values (level_hpa = 0) de las variables SURFACE.
    """
    init = _ts(run["init_time"])
    sfc: dict[str, dict[datetime, float | None]] = defaultdict(dict)
    for r in surface:
        sfc[r["variable"]][_ts(r["valid_time"])] = r["value"]
    profs = sorted(profiles, key=lambda r: r["valid_time"])
    times = [_ts(p["valid_time"]) for p in profs]
    tu = [int(t.timestamp()) for t in times]
    col = {v: [sfc[v].get(t) for t in times] for v in ("pressure_msl", "temperature_2m", "wind_direction_10m")}

    derived, index = [], []
    for i, (row, t) in enumerate(zip(profs, times, strict=True)):
        base = {"run_id": run["id"], "location_id": row["location_id"], "valid_time": t.isoformat()}
        try:
            prof = params.build_profile(
                levels_hpa=row["levels_hpa"], temperature_c=row["temperature_c"],
                relative_humidity=row["relative_humidity"], wind_speed_ms=row["wind_speed_ms"],
                wind_direction_deg=row["wind_direction_deg"], geopotential_height_m=row["geopotential_height_m"],
                surface_pressure_hpa=sfc["surface_pressure"].get(t), t2m_c=sfc["temperature_2m"].get(t),
                td2m_c=sfc["dew_point_2m"].get(t), wind10_speed_ms=sfc["wind_speed_10m"].get(t),
                wind10_dir_deg=sfc["wind_direction_10m"].get(t))
            res = params.compute(prof)
            vals, missing, nlev, nb1 = res.values, res.missing, res.profile_levels, res.levels_below_1km
        except ValueError as e:  # perfil no construible: se declara, no se rellena
            vals, nlev, nb1 = {k: None for k in UNITS if k != "frontal_signal"}, 0, 0
            missing = {k: f"perfil no construible: {e}" for k in vals}
            prof_ok = False
        else:
            prof_ok = True
        vals = dict(vals)
        vals["frontal_signal"] = icf.frontal_signal(tu, i, col["pressure_msl"], col["temperature_2m"],
                                                    col["wind_direction_10m"], cfg)
        if vals["frontal_signal"] is None:
            missing["frontal_signal"] = f"sin serie completa en ±{cfg['frontal_signal']['window_h']} h"
        high_unc = nb1 < 3
        for k, unit in UNITS.items():
            v = vals.get(k)
            derived.append({**base, "parameter": k, "value": v, "unit": unit,
                            "missing_reason": None if v is not None else (missing.get(k) or "no calculable"),
                            "algorithm_version": params.ALGORITHM_VERSION, "profile_levels": nlev,
                            "levels_below_1km": nb1, "high_uncertainty": high_unc})
        ev = icf.evaluate(vals, cfg)
        index.append({**base, "model_version": cfg["version"], "status": ev["status"], "icf": ev["icf"],
                      "regime": ev["regime"],
                      "level_label": ev["level"]["label"] if ev["level"] else None,
                      "level_color": ev["level"]["color"] if ev["level"] else None,
                      "lead_hours": (t - init).total_seconds() / 3600, "regimes": ev["regimes"],
                      "inputs": {k: vals.get(k) for k in UNITS},
                      "_levels_below_1km": nb1 if prof_ok else None})
    return derived, index


def finalize(index_rows: list[dict], cfg: dict, source_degraded: bool) -> list[dict]:
    """Dispersión entre modelos (mismo punto y hora de validez) y confianza."""
    by_key: dict[tuple, list[float]] = defaultdict(list)
    for r in index_rows:
        if r["icf"] is not None:
            by_key[(r["location_id"], r["valid_time"])].append(r["icf"])
    out = []
    for r in index_rows:
        vals = by_key.get((r["location_id"], r["valid_time"]), [])
        spread = (max(vals) - min(vals)) if len(vals) >= 2 else None
        best = next((g for g in r["regimes"] if g["regime"] == r["regime"]), None)
        missing_minor = bool(best and best["missing"])
        label, reasons = icf.confidence(
            lead_hours=r["lead_hours"], missing_minor=missing_minor, levels_below_1km=r["_levels_below_1km"],
            model_spread=spread, source_degraded=source_degraded, has_observations=False, cfg=cfg)
        if r["status"] == "datos_insuficientes":
            label, reasons = "baja", ["datos insuficientes para calcular el índice", *reasons]
        row = {k: v for k, v in r.items() if not k.startswith("_")}
        out.append({**row, "model_spread": spread, "confidence": label, "confidence_reasons": reasons})
    return out


def _paged(db, table: str, params_: dict, page: int = 1000) -> list[dict]:
    rows, off = [], 0
    while True:
        chunk = db.select(table, {**params_, "limit": str(page), "offset": str(off)})
        rows.extend(chunk)
        if len(chunk) < page:
            return rows
        off += page


def run(db, cfg_path=icf.CONFIG_PATH) -> int:
    from sevt_ingest.runlog import ingest_run

    cfg = icf.load_config(cfg_path)
    raw = cfg_path.read_bytes()
    with ingest_run(db, ENGINE_SOURCE_ID, "compute-index") as rr:
        db.upsert("model_versions", [{
            "version": cfg["version"], "algorithm_version": params.ALGORITHM_VERSION,
            "config": yaml.safe_load(raw), "config_sha256": hashlib.sha256(raw).hexdigest(),
            "notes": "Pesos y umbrales en engine/config; ver docs/METHODOLOGY.md"}], "version",
            ignore_duplicates=True)
        stored = db.select("model_versions", {"version": f"eq.{cfg['version']}", "select": "config_sha256"})
        if stored and stored[0]["config_sha256"] != hashlib.sha256(raw).hexdigest():
            raise RuntimeError(f"La configuración cambió sin cambiar la versión {cfg['version']}: crear una nueva")
        status = db.select("source_status_v", {"source_id": f"eq.{SOURCE_ID}", "select": "status"})
        degraded = not status or status[0]["status"] != "operativa"
        runs = db.select("latest_model_runs", {"source_id": f"eq.{SOURCE_ID}", "select": "id,model,init_time"})
        if not runs:
            raise RuntimeError("No hay corridas de modelo ingeridas")
        all_index, n_derived = [], 0
        for run_ in runs:
            profs = _paged(db, "model_profiles", {"run_id": f"eq.{run_['id']}", "order": "location_id,valid_time"})
            sfc = _paged(db, "model_values", {
                "run_id": f"eq.{run_['id']}", "level_hpa": "eq.0", "variable": f"in.({','.join(SURFACE)})",
                "select": "location_id,valid_time,variable,value", "order": "location_id,valid_time,variable"})
            by_loc_p, by_loc_s = defaultdict(list), defaultdict(list)
            for p in profs:
                by_loc_p[p["location_id"]].append(p)
            for s in sfc:
                by_loc_s[s["location_id"]].append(s)
            for loc, rows in by_loc_p.items():
                derived, index = compute_location(run_, rows, by_loc_s[loc], cfg)
                db.upsert("derived_parameters", derived, "run_id,location_id,valid_time,parameter")
                n_derived += len(derived)
                all_index.extend(index)
            rr.notes.append(f"{run_['model']} {run_['init_time']}: {len(by_loc_p)} puntos")
        final = finalize(all_index, cfg, degraded)
        db.upsert("index_results", final, "run_id,location_id,valid_time,model_version")
        rr.rows_written = n_derived + len(final)
        rr.latest_data_time = max(_ts(r["init_time"]) for r in runs)
        print(json.dumps({"runs": len(runs), "derived": n_derived, "index": len(final),
                          "source_degraded": degraded}, ensure_ascii=False))
    return 0


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Calcula parámetros derivados e ICF").parse_args(argv)
    from sevt_ingest.db import Db
    return run(Db.from_env())


if __name__ == "__main__":
    sys.exit(main())
