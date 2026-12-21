"""Tests del ICF. Datos: fixture real Open-Meteo Historical Forecast (GFS) del 2025-05-25 en Puerto Varas
(ver *.source.json). Lo que se verifica es la lógica (compuertas, faltantes, confianza) y que el caso
documentado no pase inadvertido; NO es una validación estadística (eso es la sección 6.7)."""
import json
from pathlib import Path

import pytest
from test_params import _hist_profiles

from sevt_engine import icf, params

FIX = Path(__file__).parent / "fixtures" / "openmeteo_histfc_gfs_puertovaras_20250525.json"
CFG = icf.load_config()


def test_piecewise_clamps_and_interpolates():
    pts = [[0, 0], [150, 1]]
    assert icf.piecewise(-10, pts) == 0
    assert icf.piecewise(75, pts) == pytest.approx(0.5)
    assert icf.piecewise(999, pts) == 1
    assert icf.piecewise(1500, [[1000, 1], [2000, 0]]) == pytest.approx(0.5)


def test_missing_heavy_ingredient_is_insufficient_not_renormalized():
    p = {"mucape": 50, "srh0500": None, "sherbe": 1.2, "frontal_signal": 1.0, "mllcl_m": 500}
    r = icf.evaluate_regime("B", CFG["regimes"]["B"], p, CFG["missing_weight_threshold"])
    assert r.status == "datos_insuficientes" and r.icf is None


def test_gate_closed_gives_zero_and_all_points_lost():
    p = {"mucape": 0, "srh0500": -200, "sherbe": 2, "frontal_signal": 1.0, "mllcl_m": 500}
    r = icf.evaluate_regime("B", CFG["regimes"]["B"], p, CFG["missing_weight_threshold"])
    assert r.status == "compuerta_cerrada" and r.icf == 0
    assert sum(c["points_lost"] for c in r.contributions) == pytest.approx(100)


def test_positive_srh_contributes_nothing_in_southern_hemisphere():
    p = {"mucape": 50, "srh0500": +200, "sherbe": 0, "frontal_signal": 0, "mllcl_m": 2500}
    r = icf.evaluate_regime("B", CFG["regimes"]["B"], p, CFG["missing_weight_threshold"])
    assert r.icf == 0


def test_confidence_capped_without_observations():
    label, reasons = icf.confidence(lead_hours=6, missing_minor=False, levels_below_1km=5, model_spread=5,
                                    source_degraded=False, has_observations=False, cfg=CFG)
    assert label == "media" and any("observaciones" in r for r in reasons)
    label, _ = icf.confidence(lead_hours=60, missing_minor=True, levels_below_1km=2, model_spread=None,
                              source_degraded=False, has_observations=False, cfg=CFG)
    assert label == "baja"


def test_frontal_signal_needs_both_window_ends():
    t = [0, 3600, 7200]
    assert icf.frontal_signal(t, 1, [1, 0, 1], [10, 9, 8], [0, 0, 250], CFG) is None


def test_puerto_varas_case_day():
    h = json.loads(FIX.read_text())["hourly"]
    profs, times = _hist_profiles(), h["time"]
    out = []
    for i, t in enumerate(times):
        v = params.compute(profs[t]).values
        v["frontal_signal"] = icf.frontal_signal(times, i, h["pressure_msl"], h["temperature_2m"],
                                                 h["wind_direction_10m"], CFG)
        out.append(icf.evaluate(v, CFG))
    # Madrugada y mañana (00–15 UTC): sin CAPE → 0.
    assert all(r["icf"] == 0 for r in out[:16])
    # Ventana del evento (19:05 UTC): régimen HSLC en nivel ≥ "altamente favorables".
    for k in (18, 19, 20):
        assert out[k]["regime"] == "B" and out[k]["icf"] >= 60
    # Sin t+3 h dentro de la fixture la señal frontal es "sin dato" y B no se calcula (peso 0,25 ≥ 0,20).
    b23 = next(r for r in out[23]["regimes"] if r["regime"] == "B")
    assert b23["status"] == "datos_insuficientes"
    # Régimen C sin funciones definidas → nunca puntúa.
    assert all(next(r for r in o["regimes"] if r["regime"] == "C")["icf"] is None for o in out)
