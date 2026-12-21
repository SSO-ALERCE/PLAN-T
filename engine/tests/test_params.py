"""Pruebas del motor con un radiosondeo real (UWyo 85799, 25-05-2025 12 UTC; ver *.source.json)."""
import json
from pathlib import Path

import numpy as np
import pytest

from sevt_engine import params

FX = Path(__file__).parent / "fixtures"


def _uwyo_parse():
    from sevt_ingest.uwyo import parse  # paquete hermano (pip install -e ../ingest)
    return parse


@pytest.fixture(scope="module")
def sounding_profile():
    page = (FX / "uwyo_85799_2025052512.html").read_text(encoding="utf-8", errors="replace")
    _, levels = _uwyo_parse()(page)
    lv = [x for x in levels if None not in (x["height_m"], x["temperature_c"], x["dewpoint_c"],
                                             x["wind_dir_deg"], x["wind_speed_ms"])]
    z0 = lv[0]["height_m"]
    u, v = params.wind_components(np.array([x["wind_speed_ms"] for x in lv]), np.array([x["wind_dir_deg"] for x in lv]))
    z = np.array([x["height_m"] - z0 for x in lv])
    return params.Profile(np.array([x["pressure_hpa"] for x in lv]), z,
                          np.array([x["temperature_c"] for x in lv]), np.array([x["dewpoint_c"] for x in lv]),
                          u, v, int(((z > 0) & (z <= 1000)).sum()))


def test_fixture_has_provenance():
    meta = json.loads((FX / "uwyo_85799_2025052512.source.json").read_text())
    assert meta["url"].startswith("https://weather.uwyo.edu/")


def test_against_uwyo_reported_indices(sounding_profile):
    """UWyo publica en la misma página: MUCAPE = 0; LCL = 917,0 hPa; T_LCL = 5,3 °C; LCLZ = 753 m (s.n.m.).
    UWyo usa una parcela mezclada en los 500 m inferiores: se reproduce con MetPy para validar el cálculo."""
    import metpy.calc as mp
    from metpy.units import units
    r = params.compute(sounding_profile)
    assert r.values["mucape"] == pytest.approx(0.0, abs=25)
    pr = sounding_profile
    p, t, td = pr.pressure_hpa * units.hPa, pr.temperature_c * units.degC, pr.dewpoint_c * units.degC
    top = pr.pressure_hpa[pr.height_agl_m <= 500][-1]
    p0, t0, td0 = mp.mixed_parcel(p, t, td, depth=(pr.pressure_hpa[0] - top) * units.hPa)
    lcl_p, lcl_t = mp.lcl(p0, t0, td0)
    assert lcl_p.m_as("hPa") == pytest.approx(917.0, abs=1.0)
    assert lcl_t.m_as("degC") == pytest.approx(5.3, abs=0.1)
    assert np.interp(-lcl_p.m_as("hPa"), -pr.pressure_hpa, pr.height_agl_m) + 88 == pytest.approx(753, abs=10)
    assert r.levels_below_1km > 50  # sondeo de alta resolución


def test_southern_hemisphere_sign_and_composites(sounding_profile):
    r = params.compute(sounding_profile)
    for k in ("srh0500", "srh01", "srh03", "bwd01_ms", "bwd06_ms", "lr03_c_km", "lr75_c_km"):
        assert r.values[k] is not None, (k, r.missing.get(k))
    # Sin CAPE: EBSMU = 0 (sin capa efectiva) → SHERBE = 0 y STP = 0, nunca un valor inventado.
    assert r.values["ebsmu_ms"] == 0.0
    assert r.values["sherbe"] == 0.0
    assert r.values["stp_marin"] == 0.0


def test_stp_marin_terms_and_sign():
    # Entorno ciclónico HS: SRH500 negativa → STP negativa (Marín et al. 2024, umbral ≤ −0,3)
    assert params.stp_marin(300, 800, -150, 25, -10) == pytest.approx(0.2 * 1 * -2 * 1.25 * 1)
    assert params.stp_marin(300, 2500, -150, 25, -10) == 0.0      # LCL > 2000 m
    assert params.stp_marin(300, 800, -150, 10, -10) == 0.0       # EBSMU < 12,5 m/s
    assert params.stp_marin(300, 800, -150, 40, -10) == pytest.approx(0.2 * -2 * 1.5)  # tope 1,5
    assert params.stp_marin(300, 800, -150, 25, -250) == 0.0      # CIN < −200


def _hist_profiles():
    from sevt_ingest.open_meteo import LEVELS_HPA
    d = json.loads((FX / "openmeteo_histfc_gfs_puertovaras_20250525.json").read_text())
    h = d["hourly"]
    lv = [p for p in LEVELS_HPA if any(x is not None for x in h[f"temperature_{p}hPa"])]
    out = {}
    for i, t in enumerate(h["time"]):
        def g(v, i=i):
            return [h[f"{v}_{p}hPa"][i] for p in lv]
        out[t] = params.build_profile(
            levels_hpa=lv, temperature_c=g("temperature"), relative_humidity=g("relative_humidity"),
            wind_speed_ms=g("wind_speed"), wind_direction_deg=g("wind_direction"),
            geopotential_height_m=g("geopotential_height"), surface_pressure_hpa=h["surface_pressure"][i],
            t2m_c=h["temperature_2m"][i], td2m_c=h["dew_point_2m"][i],
            wind10_speed_ms=h["wind_speed_10m"][i], wind10_dir_deg=h["wind_direction_10m"][i])
    return out


def test_puerto_varas_tornado_day_regression():
    """GFS (Historical Forecast API) en Puerto Varas el 25-05-2025; tornado CL0098 a las 19:05 UTC.
    Prueba de regresión física, no de calibración: un caso no valida el índice."""
    from datetime import UTC, datetime
    profs = _hist_profiles()
    res = {datetime.fromtimestamp(t, UTC).hour: params.compute(p).values for t, p in profs.items()}
    assert all(res[h]["sherbe"] == 0.0 for h in range(0, 15))     # sin flotabilidad en la mañana
    assert res[18]["sherbe"] >= 1.0 and res[20]["sherbe"] >= 1.0   # umbral de Marín et al. (2024)
    assert all(res[h]["srh0500"] < 0 for h in res)                  # helicidad ciclónica negativa (HS)
    assert res[18]["stp_marin"] < 0                                  # STP con signo: negativo en el HS
    assert res[18]["mlcape"] < 500                                   # régimen de bajo CAPE
