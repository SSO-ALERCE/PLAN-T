"""Alertas preventivas (sección 8), MODO INTERNO hasta aprobar docs/VALIDATION.md.

Cada ciclo (tras calcular el ICF) y por punto:
  1. Por modelo, se toma el máximo ICF de las próximas `window_hours` con confianza aceptable en la corrida más reciente
     (s0) y en la anterior (s1).
  2. Nivel objetivo: reforzada si ≥ min_models modelos tienen s0 ≥ 60; favorables si algún modelo tiene s0 ≥ 40 y
     s1 ≥ 40; habitual si algún s0 ≥ 20.
  3. Histéresis: subir es inmediato; bajar o cerrar exige estar bajo el umbral de desactivación del nivel vigente
     durante `deactivate_cycles` ciclos.
  4. Sin datos (ningún modelo con ICF): el estado no cambia ni cuenta ciclos. La falta de datos nunca baja una alerta.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "alerts_v1.yaml"


def load_config(path: Path = CONFIG_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@dataclass
class ModelScore:
    model: str
    s0: float | None      # máx. ICF con confianza aceptable, corrida más reciente
    s1: float | None      # ídem, corrida anterior
    best_row: dict | None = None


@dataclass
class State:
    level: str | None
    low_cycles: int = 0
    history: list[dict] = field(default_factory=list)


def target_level(scores: list[ModelScore], cfg: dict) -> tuple[str | None, list[str]]:
    L = cfg["levels"]
    ref = [s.model for s in scores if s.s0 is not None and s.s0 >= L["vigilancia_reforzada"]["activate_min"]]
    if len(ref) >= L["vigilancia_reforzada"]["min_models"]:
        return "vigilancia_reforzada", ref
    fav = [s.model for s in scores if s.s0 is not None and s.s1 is not None
           and min(s.s0, s.s1) >= L["condiciones_favorables"]["activate_min"]]
    if fav:
        return "condiciones_favorables", fav
    hab = [s.model for s in scores if s.s0 is not None and s.s0 >= L["vigilancia_habitual"]["activate_min"]]
    if hab:
        return "vigilancia_habitual", hab
    return None, []


def step(prev: State, scores: list[ModelScore], cfg: dict, now: datetime) -> tuple[State, str]:
    """Devuelve el nuevo estado y la acción: 'sin_cambio' | 'abrir' | 'subir' | 'bajar' | 'cerrar' | 'sin_datos'."""
    L = cfg["levels"]
    rank = lambda lv: 0 if lv is None else L[lv]["rank"]  # noqa: E731
    current = [s.s0 for s in scores if s.s0 is not None]
    if not current:
        return prev, "sin_datos"
    tgt, _ = target_level(scores, cfg)
    peak = max(current)
    hist = list(prev.history)
    if rank(tgt) > rank(prev.level):
        action = "abrir" if prev.level is None else "subir"
        hist.append({"t": now.isoformat(), "accion": action, "nivel": tgt, "icf_max": peak})
        return State(tgt, 0, hist), action
    if prev.level is None:
        return prev, "sin_cambio"
    rule = L[prev.level]
    if peak < rule["deactivate_below"]:
        low = prev.low_cycles + 1
        if low >= rule["deactivate_cycles"]:
            action = "cerrar" if tgt is None else "bajar"
            hist.append({"t": now.isoformat(), "accion": action, "nivel": tgt, "icf_max": peak,
                         "motivo": f"ICF < {rule['deactivate_below']} durante {low} ciclo(s)"})
            return State(tgt, 0, hist), action
        return State(prev.level, low, hist), "sin_cambio"
    return State(prev.level, 0, hist), "sin_cambio"


def scores_from_rows(rows: list[dict], runs_by_model: dict[str, list[int]], cfg: dict,
                     now: datetime) -> list[ModelScore]:
    """rows: index_results (con run_id) de las 2 últimas corridas de cada modelo para un punto."""
    end = now + timedelta(hours=cfg["window_hours"])
    ok_conf = set(cfg["confidence_ok"])
    out = []
    for model, run_ids in runs_by_model.items():
        best: list[tuple[float, dict] | None] = []
        for rid in run_ids[:2]:
            cand = [r for r in rows if r["run_id"] == rid and r["icf"] is not None and r["confidence"] in ok_conf
                    and now <= _ts(r["valid_time"]) <= end]
            best.append(max(((r["icf"], r) for r in cand), key=lambda x: x[0]) if cand else None)
        while len(best) < 2:
            best.append(None)
        out.append(ModelScore(model, best[0][0] if best[0] else None, best[1][0] if best[1] else None,
                              best[0][1] if best[0] else None))
    return out


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def alert_payload(state: State, scores: list[ModelScore], loc: dict, cfg: dict, now: datetime) -> dict:
    _, agreeing = target_level(scores, cfg)
    best = max((s for s in scores if s.best_row), key=lambda s: s.s0, default=None)
    row = best.best_row if best else None
    factors = []
    if row:
        g = next((x for x in row["regimes"] if x["regime"] == row["regime"]), None)
        if g:
            factors = sorted(g["contributions"], key=lambda c: -c["points"])[:3]
            factors = [{"label": c["label"], "points": c["points"], "value": c["value"]} for c in factors]
    kind = "maritima" if loc.get("kind") == "agua" else "terrestre"
    return {
        "location_id": loc["id"], "level": state.level, "updated_at": now.isoformat(), "low_cycles": state.low_cycles,
        "window_start": now.isoformat(), "window_end": (now + timedelta(hours=cfg["window_hours"])).isoformat(),
        "regime": row["regime"] if row else None, "max_icf": best.s0 if best else None,
        "confidence": row["confidence"] if row else None, "models_agreeing": agreeing, "factors": factors,
        "basis": {"scores": [{"model": s.model, "s0": s.s0, "s1": s.s1,
                              "run_id": s.best_row["run_id"] if s.best_row else None,
                              "valid_time": s.best_row["valid_time"] if s.best_row else None} for s in scores]},
        "recommendations": cfg["recommendations"][kind], "links": cfg["links"], "rules_version": cfg["version"],
        "mode": cfg["mode"], "history": state.history,
    }


def run(db, cfg_path: Path = CONFIG_PATH) -> int:
    from sevt_ingest.runlog import ingest_run

    cfg = load_config(cfg_path)
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    with ingest_run(db, "sevt_alerts", "alerts") as rr:
        runs = db.select("model_runs", {"source_id": "eq.open_meteo_forecast", "select": "id,model,init_time",
                                        "order": "init_time.desc", "limit": "60"})
        by_model: dict[str, list[int]] = defaultdict(list)
        for r in runs:
            if len(by_model[r["model"]]) < 2:
                by_model[r["model"]].append(r["id"])
        ids = [i for v in by_model.values() for i in v]
        if not ids:
            raise RuntimeError("No hay corridas para evaluar alertas")
        locs = db.select("locations", {"active": "eq.true", "select": "id,kind,slug"})
        open_alerts = {a["location_id"]: a for a in db.select("alerts", {"closed_at": "is.null", "select": "*"})}
        counts = defaultdict(int)
        for loc in locs:
            rows = db.select("index_results", {
                "location_id": f"eq.{loc['id']}", "run_id": f"in.({','.join(map(str, ids))})",
                "valid_time": f"gte.{now.isoformat()}", "select": "run_id,valid_time,icf,confidence,regime,regimes"})
            scores = scores_from_rows(rows, by_model, cfg, now)
            prev_row = open_alerts.get(loc["id"])
            prev = State(prev_row["level"], prev_row["low_cycles"], prev_row["history"]) if prev_row else State(None)
            new, action = step(prev, scores, cfg, now)
            counts[action] += 1
            if action == "abrir":
                db.insert_returning("alerts", alert_payload(new, scores, loc, cfg, now))
            elif prev_row and action == "cerrar":
                db.patch("alerts", {"id": f"eq.{prev_row['id']}"},
                         {"closed_at": now.isoformat(), "history": new.history, "updated_at": now.isoformat()})
            elif prev_row and action in ("subir", "bajar", "sin_cambio"):
                pl = alert_payload(new, scores, loc, cfg, now)
                pl.pop("window_start")
                db.patch("alerts", {"id": f"eq.{prev_row['id']}"}, pl)
        rr.rows_written = sum(v for k, v in counts.items() if k != "sin_datos")
        rr.notes.append(", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + f" · modo {cfg['mode']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    from sevt_ingest.db import Db
    return run(Db.from_env())


if __name__ == "__main__":
    sys.exit(main())
