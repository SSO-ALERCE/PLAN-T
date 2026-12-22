"""ERA5 (fixture real ARCO-ERA5 en Puerto Montt, 2025-05-25 12Z; ver *.source.json), reglas del catálogo y métricas.
El xlsx del catálogo no se versiona (licencia no declarada): sus reglas se prueban con valores de entrada sueltos."""
import json
from datetime import UTC, datetime, time
from pathlib import Path

import pytest

from sevt_engine import catalog, era5, metrics, params

FX = Path(__file__).parent / "fixtures"


def test_era5_indices():
    assert era5.time_index(datetime(1900, 1, 1, 1, tzinfo=UTC)) == 1
    assert era5.time_index(datetime(2025, 5, 25, 12, tzinfo=UTC)) == 1099212
    with pytest.raises(ValueError):
        era5.time_index(datetime(2025, 5, 25, 12, 30, tzinfo=UTC))
    i, j, glat, glon = era5.grid_index(-41.43, -73.10)
    assert (glat, glon) == (-41.5, -73.0) and i == 526 and j == 1148


def test_era5_profile_matches_observed_sounding():
    """ERA5 vs radiosondeo UWyo 85799 del mismo instante (fixture uwyo_85799_2025052512.html)."""
    from sevt_ingest import uwyo
    rec = json.loads((FX / "era5_arco_pmo_2025052512.json").read_text())
    _, lev = uwyo.parse((FX / "uwyo_85799_2025052512.html").read_text(encoding="utf-8", errors="replace"))
    inp = era5.to_profile_inputs(rec)
    for p in (925, 850, 700, 500):
        i = inp["levels_hpa"].index(p)
        o = min(lev, key=lambda x: abs(x["pressure_hpa"] - p))
        assert abs(inp["temperature_c"][i] - o["temperature_c"]) < 1.5
        assert abs(inp["wind_speed_ms"][i] - o["wind_speed_ms"]) < 4
        assert abs(((inp["wind_direction_deg"][i] - o["wind_dir_deg"]) + 180) % 360 - 180) < 20
    res = params.compute(params.build_profile(**inp))
    assert res.values["srh0500"] < 0           # ciclónica (HS) con flujo del norte, como en el sondeo
    assert res.levels_below_1km >= 3           # 37 niveles: mejor resolución que ECMWF en Open-Meteo


def test_catalog_rules():
    assert catalog.kind_of(1, 1) == "tromba_a_tierra" and catalog.kind_of(0, 1) == "tromba"
    assert catalog.reliability("https://climatologia.meteochile.gob.cl/x") == "A"
    assert catalog.reliability("https://www.youtube.com/watch?v=x") == "B"
    assert catalog.reliability("El Mercurio de Valparaíso, 20 de junio de 1991") == "C"
    d = datetime(2019, 5, 30)
    assert catalog.utc_datetime(d, time(14, 0), time(18, 0)) == datetime(2019, 5, 30, 18, tzinfo=UTC)
    assert catalog.utc_datetime(d, time(22, 0), time(2, 0)) == datetime(2019, 5, 31, 2, tzinfo=UTC)
    assert catalog.utc_datetime(d, None, "19:00-22:00") is None


def test_metrics():
    c = metrics.contingency([True, True, False, False], [True, False, True, False])
    assert (c["a"], c["b"], c["c"], c["d"]) == (1, 1, 1, 1) and c["POD"] == 0.5 and c["CSI"] == pytest.approx(1 / 3)
    assert metrics.auc([True, False], [2, 1]) == 1.0
    assert metrics.auc([True, False], [1, 1]) == 0.5
    assert metrics.auc([True, True], [1, 2]) is None


def test_neighborhood_offsets_and_aggregation():
    from sevt_engine import retro
    assert len(retro.offsets(0)) == 1 and len(retro.offsets(1)) == 9
    a = {"icf": 40.0, "icf_A": 10.0, "icf_B": 40.0, "regime": "B", "sherbe": 0.8, "stp_marin": -0.1,
         "srh0500": -50.0, "mllcl_m": 900.0, "levels_below_1km": 4}
    b = {**a, "icf": 70.0, "icf_A": 70.0, "icf_B": 30.0, "regime": "A", "sherbe": 0.5, "stp_marin": -0.4,
         "srh0500": -20.0, "mllcl_m": 600.0}
    g = retro.aggregate([a, b])
    assert g["icf"] == 70.0 and g["regime"] == "A" and g["sherbe"] == 0.8      # máximo por parámetro
    assert g["stp_marin"] == -0.4 and g["srh0500"] == -50.0 and g["mllcl_m"] == 600.0   # mínimo (más favorable)
