"""Índice de Condiciones Favorables (ICF): categoría experimental de vigilancia, NO una probabilidad.

Implementa la sección 6 del requerimiento con la configuración versionada de config/weights_v1.yaml.
Reglas: sin renormalizar en silencio; si falta un ingrediente con peso ≥ 0,20 el régimen es
"Datos insuficientes"; todo resultado lleva confianza y contribuciones por ingrediente.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "weights_v1.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict:
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key, reg in cfg["regimes"].items():
        total = sum(i["weight"] for i in reg["ingredients"])
        if not math.isclose(total, 1.0, abs_tol=1e-9):
            raise ValueError(f"Los pesos del régimen {key} suman {total}, no 1")
    return cfg


def piecewise(x: float, points: list[list[float]]) -> float:
    pts = sorted(points)
    if x <= pts[0][0]:
        y = pts[0][1]
    elif x >= pts[-1][0]:
        y = pts[-1][1]
    else:
        y = next(y0 + (y1 - y0) * (x - x0) / (x1 - x0)
                 for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False) if x0 <= x <= x1)
    return min(1.0, max(0.0, y))


@dataclass
class RegimeResult:
    regime: str
    name: str
    status: str                      # "ok" | "datos_insuficientes" | "compuerta_cerrada"
    icf: float | None
    gate_open: bool | None
    contributions: list[dict] = field(default_factory=list)
    missing: list[dict] = field(default_factory=list)
    reason: str | None = None


def _gate(gate: dict, p: dict) -> tuple[bool | None, str | None]:
    ops = {">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b}
    for cond in gate["all"]:
        val = p.get(cond["param"])
        if val is None:
            return None, f"compuerta sin dato: {cond['param']}"
        if not ops[cond["op"]](val, cond["value"]):
            return False, f"{cond['param']} = {val:.2f} no cumple {cond['op']} {cond['value']}"
    return True, None


def evaluate_regime(key: str, reg: dict, p: dict, threshold: float) -> RegimeResult:
    contribs, missing = [], []
    for ing in reg["ingredients"]:
        raw = p.get(ing["param"])
        if raw is None or ing.get("points") is None:
            missing.append({"id": ing["id"], "label": ing["label"], "weight": ing["weight"],
                            "reason": "sin dato" if ing.get("points") is not None
                            else "función no definida (pendiente)"})
            continue
        x = -raw if ing.get("transform") == "negate" else raw
        f = piecewise(x, ing["points"])
        contribs.append({"id": ing["id"], "label": ing["label"], "param": ing["param"], "value": raw,
                         "weight": ing["weight"], "f": round(f, 4), "points": round(100 * ing["weight"] * f, 2),
                         "points_lost": round(100 * ing["weight"] * (1 - f), 2), "source": ing["source"]})
    blocking = [m for m in missing if m["weight"] >= threshold]
    if blocking:
        return RegimeResult(key, reg["name"], "datos_insuficientes", None, None, contribs, missing,
                            "falta: " + ", ".join(m["label"] for m in blocking))
    gate_open, gate_reason = _gate(reg["gate"], p)
    if gate_open is None:
        return RegimeResult(key, reg["name"], "datos_insuficientes", None, None, contribs, missing, gate_reason)
    base = sum(c["points"] for c in contribs)  # faltantes con peso < umbral aportan 0 (no se renormaliza)
    icf = round(base, 1) if gate_open else 0.0
    if not gate_open:
        for c in contribs:
            c["points_lost"] = round(c["points_lost"] + c["points"], 2)
            c["points"] = 0.0
    return RegimeResult(key, reg["name"], "ok" if gate_open else "compuerta_cerrada", icf, gate_open,
                        contribs, missing, gate_reason)


def level_for(icf: float | None, cfg: dict) -> dict | None:
    if icf is None:
        return None
    v = round(icf)
    return next(lv for lv in cfg["levels"] if lv["min"] <= v <= lv["max"])


def evaluate(p: dict, cfg: dict) -> dict:
    """p: parámetros (derivados + señal frontal + SST si existe). Devuelve el resultado completo."""
    thr = cfg["missing_weight_threshold"]
    regs = [evaluate_regime(k, r, p, thr) for k, r in cfg["regimes"].items()]
    usable = [r for r in regs if r.icf is not None]
    best = max(usable, key=lambda r: r.icf) if usable else None
    return {
        "version": cfg["version"],
        "icf": best.icf if best else None,
        "regime": best.regime if best else None,
        "regime_name": best.name if best else None,
        "level": level_for(best.icf if best else None, cfg),
        "regimes": [r.__dict__ for r in regs],
        "status": "ok" if best else "datos_insuficientes",
    }


def confidence(*, lead_hours: float, missing_minor: bool, levels_below_1km: int | None, model_spread: float | None,
               source_degraded: bool, has_observations: bool, cfg: dict) -> tuple[str, list[str]]:
    score, reasons = 3, []
    if lead_hours > 48:
        score -= 1
        reasons.append(f"plazo de pronóstico {lead_hours:.0f} h (> 48 h)")
    if missing_minor:
        score -= 1
        reasons.append("falta un ingrediente de peso menor")
    if levels_below_1km is not None and levels_below_1km < 3:  # None: sin perfil (ya es datos insuficientes)
        score -= 1
        reasons.append(f"solo {levels_below_1km} niveles bajo 1 km")
    if model_spread is None:
        score -= 1
        reasons.append("un solo modelo disponible para comparar")
    elif model_spread > 20:
        score -= 1
        reasons.append(f"dispersión entre modelos de {model_spread:.0f} puntos")
    if source_degraded:
        score -= 1
        reasons.append("la fuente de pronóstico no está operativa (ver estado de fuentes)")
    label = "alta" if score >= 3 else "media" if score == 2 else "baja"
    if not has_observations and label == "alta":
        label = cfg["confidence"]["max_without_observations"]
        reasons.append("sin observaciones integradas: todo es pronóstico")
    return label, reasons


def frontal_signal(times_unix: list[int], i: int, mslp: list, t2m: list, wdir: list, cfg: dict) -> float | None:
    """Fracción de criterios de paso frontal cumplidos en ±window_h alrededor del índice i.
    Requiere pasos horarios o trihorarios con datos en t−w, t y t+w; si falta alguno → None (sin dato)."""
    fc = cfg["frontal_signal"]
    w = fc["window_h"] * 3600
    idx = {t: k for k, t in enumerate(times_unix)}
    t0 = times_unix[i]
    a, b = idx.get(t0 - w), idx.get(t0 + w)
    if a is None or b is None:
        return None
    if None in (mslp[a], mslp[i], mslp[b], t2m[a], t2m[b], wdir[a], wdir[b]):
        return None
    c1 = (mslp[i] - mslp[a]) < 0 < (mslp[b] - mslp[i])
    c2 = (t2m[a] - t2m[b]) >= fc["temp_drop_c"]
    shift = abs(((wdir[b] - wdir[a]) + 180) % 360 - 180)
    lo, hi = fc["post_frontal_sector_deg"]
    c3 = shift >= fc["wind_shift_deg"] and lo <= wdir[b] <= hi
    return (int(c1) + int(c2) + int(c3)) / 3
