"""Pruebas sobre respuestas reales guardadas (ver *.source.json para URL y fecha de captura)."""
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from sevt_ingest import goes_glm, open_meteo, uwyo

FX = Path(__file__).parent / "fixtures"


def _load(name):
    return json.loads((FX / name).read_text())


def test_every_fixture_has_provenance():
    data = [p for p in FX.iterdir() if not p.name.endswith(".source.json")]
    for p in data:
        if p.name.startswith("openmeteo_meta"):
            continue  # se registra en openmeteo_gfs_global_2pts.source.json (meta_url)
        stem = p.name.split("_e2026")[0].removesuffix(".json").removesuffix(".html").removesuffix(".nc")
        src = list(FX.glob(stem + "*.source.json"))
        assert src, f"Fixture sin archivo de procedencia: {p.name}"
        meta = json.loads(src[0].read_text())
        assert meta["url"].startswith("https://") and meta["fetched_at"]


# Las fixtures de Open-Meteo se capturaron el 2026-12-21 antes de agregar surface_pressure a la ingesta;
# la recaptura falló por HTTP 429 (cuota de la IP compartida). Se prueban con las variables de esa captura.
CAPTURED_VARS = {k: v for k, v in open_meteo.SURFACE_VARS.items() if k != "surface_pressure"}


def test_missing_requested_variable_is_an_error():
    payload = _load("openmeteo_ecmwf_ifs025_1pt.json")
    init = datetime.fromtimestamp(payload["hourly"]["time"][0], UTC)
    with pytest.raises(RuntimeError, match="surface_pressure"):
        open_meteo.transform([1], [payload], 1, init, 10800)


def test_gfs_transform_keeps_only_this_run_and_no_invented_values():
    meta = _load("openmeteo_meta_ncep_gfs025.json")
    init = datetime.fromtimestamp(meta["last_run_initialisation_time"], UTC)
    payload = _load("openmeteo_gfs_global_2pts.json")
    values, profiles, summary = open_meteo.transform([1, 2], payload, 99, init, meta["temporal_resolution_seconds"],
                                                   CAPTURED_VARS)
    assert values and profiles
    assert all(datetime.fromisoformat(v["valid_time"]) >= init for v in values)
    # Cada valor nulo debe traer su causa; ningún valor se fabrica.
    assert all(v["value"] is not None or v["missing_reason"] for v in values)
    # GFS entrega CIN y LI (verificado 2026-12-21)
    assert "convective_inhibition" not in summary["absent_surface_vars"]
    assert summary["levels_used"][:6] == [1000, 975, 950, 925, 900, 875]
    raw = payload[0]["hourly"]
    i = raw["time"].index(int(init.timestamp()))
    v = next(x for x in values
             if x["location_id"] == 1 and x["variable"] == "cape" and x["valid_time"] == init.isoformat())
    assert v["value"] == raw["cape"][i]


def test_ecmwf_only_native_3h_steps_and_declares_absent_variables():
    payload = _load("openmeteo_ecmwf_ifs025_1pt.json")
    times = payload["hourly"]["time"]
    init = datetime.fromtimestamp(times[0], UTC)  # primera hora de la respuesta tomada como inicio de prueba
    values, profiles, summary = open_meteo.transform([1], [payload], 1, init, 10800, CAPTURED_VARS)
    hours = {datetime.fromisoformat(v["valid_time"]).hour for v in values}
    assert hours <= {0, 3, 6, 9, 12, 15, 18, 21}
    assert set(summary["absent_surface_vars"]) == {"convective_inhibition", "lifted_index", "boundary_layer_height"}
    cin = [v for v in values if v["variable"] == "convective_inhibition"]
    assert all(v["value"] is None and v["missing_reason"] == open_meteo.NO_VARIABLE for v in cin)
    # ECMWF en Open-Meteo: solo 3 niveles bajo 700 hPa → la ingesta lo registra
    assert [p for p in summary["levels_used"] if p > 700] == [1000, 925, 850]


def test_native_steps_drops_hours_before_init():
    init = datetime(2026, 12, 21, 6, tzinfo=UTC)
    t0 = int(datetime(2026, 12, 21, 0, tzinfo=UTC).timestamp())
    times = [t0 + 3600 * k for k in range(100)]
    idx = open_meteo.native_steps(times, init, 3600)
    assert times[idx[0]] == int(init.timestamp())
    assert times[idx[-1]] == int(init.timestamp()) + 72 * 3600


def test_uwyo_parse_real_sounding():
    page = (FX / "uwyo_85799_2025052512.html").read_text(encoding="utf-8", errors="replace")
    obs, levels = uwyo.parse(page)
    assert obs == datetime(2025, 5, 25, 12, tzinfo=UTC)
    first = levels[0]
    # Primera fila del sondeo real: 994.0 hPa, 88 m, 10.0 °C, 6.2 °C, 10°, 17.0 m/s
    assert first == {"pressure_hpa": 994.0, "height_m": 88.0, "temperature_c": 10.0, "dewpoint_c": 6.2,
                     "wind_dir_deg": 10.0, "wind_speed_ms": 17.0}
    assert len(levels) > 1000
    pres = [lv["pressure_hpa"] for lv in levels]
    assert pres == sorted(pres, reverse=True)


def test_uwyo_parse_rejects_page_without_sounding():
    with pytest.raises(uwyo.NoSounding):
        uwyo.parse("<html><body>No data</body></html>")


def test_glm_real_file():
    nc = next(FX.glob("OR_GLM-L2-LCFA_*.nc"))
    lat, lon = goes_glm.read_flashes(nc.read_bytes())
    assert lat.size > 0 and lat.size == lon.size
    assert (lat >= -57.6).all() and (lat <= 57.6).all()
    assert goes_glm.file_start(nc.name) == datetime(2026, 12, 21, 13, 9, 20, tzinfo=UTC)


def test_glm_windows():
    w = goes_glm.window_bounds(datetime(2026, 12, 21, 13, 7, tzinfo=UTC), 2)
    assert w == [(datetime(2026, 12, 21, 12, 30, tzinfo=UTC), datetime(2026, 12, 21, 12, 45, tzinfo=UTC)),
                 (datetime(2026, 12, 21, 12, 45, tzinfo=UTC), datetime(2026, 12, 21, 13, 0, tzinfo=UTC))]
    assert goes_glm.FILES_PER_WINDOW == 45
