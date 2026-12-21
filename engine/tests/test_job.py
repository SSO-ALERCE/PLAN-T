"""Proceso del motor sobre filas con la forma de la base, generadas por la transformación real de la ingesta
a partir de la fixture Historical Forecast (GFS, Puerto Varas, 2025-05-25; ver *.source.json)."""
import json
from datetime import UTC, datetime
from pathlib import Path

from sevt_ingest import open_meteo

from sevt_engine import icf, job

FIX = Path(__file__).parent / "fixtures" / "openmeteo_histfc_gfs_puertovaras_20250525.json"
CFG = icf.load_config()


def _rows():
    payload = json.loads(FIX.read_text())
    init = datetime.fromtimestamp(payload["hourly"]["time"][0], UTC)  # 00 UTC: primera hora del día descargado
    values, profiles, _ = open_meteo.transform([7], [payload], 1, init, 3600, open_meteo.SURFACE_VARS)
    surface = [v for v in values if v["variable"] in job.SURFACE]
    return {"id": 1, "model": "gfs_global", "init_time": init.isoformat()}, profiles, surface


def test_compute_location_rows_are_traceable_and_complete():
    run, profiles, surface = _rows()
    derived, index = job.compute_location(run, profiles, surface, CFG)
    assert len(index) == 24 and len(derived) == 24 * len(job.UNITS)
    assert all(d["value"] is not None or d["missing_reason"] for d in derived)
    assert all(d["algorithm_version"] == "params-v1" for d in derived)
    by_hour = {datetime.fromisoformat(r["valid_time"]).hour: r for r in index}
    assert by_hour[19]["regime"] == "B" and by_hour[19]["icf"] >= 60
    assert by_hour[19]["lead_hours"] == 19


def test_finalize_single_model_confidence_and_insufficient():
    run, profiles, surface = _rows()
    _, index = job.compute_location(run, profiles, surface, CFG)
    final = job.finalize(index, CFG, source_degraded=False)
    assert all(r["model_spread"] is None for r in final)
    assert all(r["confidence"] in ("media", "baja") for r in final)  # nunca "alta" sin observaciones
    assert all("_levels_below_1km" not in r for r in final)
    assert all(r["confidence"] == "baja" for r in final if r["status"] == "datos_insuficientes")


def test_missing_surface_pressure_declares_instead_of_filling():
    run, profiles, surface = _rows()
    surface = [s for s in surface if s["variable"] != "surface_pressure"]
    derived, index = job.compute_location(run, profiles, surface, CFG)
    assert all(r["status"] == "datos_insuficientes" and r["icf"] is None for r in index)
    final = job.finalize(index, CFG, source_degraded=False)
    assert not any("niveles bajo 1 km" in x for r in final for x in r["confidence_reasons"])
    cape = [d for d in derived if d["parameter"] == "mlcape"]
    assert all(d["value"] is None and "perfil no construible" in d["missing_reason"] for d in cape)
