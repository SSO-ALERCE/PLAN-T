"""Reglas de alertas (sección 8) como máquina de estados. Valores de ICF de entrada sueltos: se prueba la lógica."""
from datetime import UTC, datetime

from sevt_engine.alerts import ModelScore, State, load_config, step, target_level

CFG = load_config()
NOW = datetime(2026, 12, 21, 18, tzinfo=UTC)


def s(model, s0, s1=None):
    return ModelScore(model, s0, s1)


def test_targets():
    assert target_level([s("gfs", 25)], CFG)[0] == "vigilancia_habitual"
    assert target_level([s("gfs", 45, 10)], CFG)[0] == "vigilancia_habitual"       # una sola corrida ≥ 40
    assert target_level([s("gfs", 45, 41)], CFG)[0] == "condiciones_favorables"    # dos corridas consecutivas
    assert target_level([s("gfs", 70, 70)], CFG)[0] == "condiciones_favorables"    # un solo modelo ≥ 60
    lv, models = target_level([s("gfs", 65), s("icon", 61), s("ecmwf", 10)], CFG)
    assert lv == "vigilancia_reforzada" and set(models) == {"gfs", "icon"}


def test_hysteresis_and_missing_data():
    st, a = step(State(None), [s("gfs", 45, 42)], CFG, NOW)
    assert (st.level, a) == ("condiciones_favorables", "abrir")
    st, a = step(st, [s("gfs", 35, 45)], CFG, NOW)          # 35 ≥ 30: se mantiene
    assert (st.level, a, st.low_cycles) == ("condiciones_favorables", "sin_cambio", 0)
    st, a = step(st, [s("gfs", 25)], CFG, NOW)              # 1.er ciclo bajo 30
    assert (st.level, st.low_cycles) == ("condiciones_favorables", 1)
    st, a = step(st, [s("gfs", None)], CFG, NOW)            # sin datos: no cuenta ni baja
    assert (st.level, st.low_cycles, a) == ("condiciones_favorables", 1, "sin_datos")
    st, a = step(st, [s("gfs", 25)], CFG, NOW)              # 2.º ciclo bajo 30 → baja a habitual
    assert (st.level, a) == ("vigilancia_habitual", "bajar")
    st, a = step(st, [s("gfs", 10)], CFG, NOW)              # habitual se cierra con un ciclo < 20
    assert (st.level, a) == (None, "cerrar")
    assert [h["accion"] for h in st.history] == ["abrir", "bajar", "cerrar"]


def test_mode_is_internal():
    assert CFG["mode"] == "interna"
