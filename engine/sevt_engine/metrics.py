"""Métricas de verificación dicotómica y ROC (sección 10). Con pocos eventos son indicativas: se informan tamaños
de muestra e intervalos bootstrap. FAR depende de la proporción eventos/días sin evento elegida para la muestra,
no de la climatología: no es la tasa de falsas alarmas operativa."""
from __future__ import annotations

import random


def contingency(obs: list[bool], fc: list[bool]) -> dict:
    a = sum(o and f for o, f in zip(obs, fc, strict=True))          # aciertos
    b = sum((not o) and f for o, f in zip(obs, fc, strict=True))    # falsas alarmas
    c = sum(o and not f for o, f in zip(obs, fc, strict=True))      # sorpresas
    d = sum((not o) and not f for o, f in zip(obs, fc, strict=True))
    div = lambda x, y: (x / y) if y else None  # noqa: E731
    return {"a": a, "b": b, "c": c, "d": d, "POD": div(a, a + c), "FAR": div(b, a + b), "CSI": div(a, a + b + c),
            "sesgo": div(a + b, a + c), "POFD": div(b, b + d)}


def auc(obs: list[bool], score: list[float]) -> float | None:
    """AUC por Mann-Whitney (empates = 0,5)."""
    pos = [s for o, s in zip(obs, score, strict=True) if o]
    neg = [s for o, s in zip(obs, score, strict=True) if not o]
    if not pos or not neg:
        return None
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def auc_ci(obs, score, n_boot=1000, seed=7) -> tuple[float | None, float | None]:
    rng = random.Random(seed)
    idx = list(range(len(obs)))
    vals = []
    for _ in range(n_boot):
        s = [rng.choice(idx) for _ in idx]
        v = auc([obs[i] for i in s], [score[i] for i in s])
        if v is not None:
            vals.append(v)
    if not vals:
        return None, None
    vals.sort()
    return vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]


def roc_points(obs, score) -> list[dict]:
    pts = []
    for thr in sorted(set(score), reverse=True):
        c = contingency(obs, [s >= thr for s in score])
        pts.append({"umbral": thr, "POD": c["POD"], "POFD": c["POFD"]})
    return pts


SCORES = {
    "ICF (máx. regímenes)": lambda r: r["icf"],
    "ICF régimen A": lambda r: r["icf_A"],
    "ICF régimen B": lambda r: r["icf_B"],
    "SHERBE": lambda r: r["sherbe"],
    "−STP Marín": lambda r: None if r["stp_marin"] is None else -r["stp_marin"],
    "MLCAPE": lambda r: r["mlcape"],
    "−SRH 0–500 m": lambda r: None if r["srh0500"] is None else -r["srh0500"],
}
THRESHOLDS = {
    "ICF ≥ 20": lambda r: r["icf"] is not None and r["icf"] >= 20,
    "ICF ≥ 40": lambda r: r["icf"] is not None and r["icf"] >= 40,
    "ICF ≥ 60": lambda r: r["icf"] is not None and r["icf"] >= 60,
    "Régimen B ≥ 40": lambda r: r["icf_B"] is not None and r["icf_B"] >= 40,
    "Régimen A ≥ 40": lambda r: r["icf_A"] is not None and r["icf_A"] >= 40,
    "SHERBE ≥ 1 (Marín 2024)": lambda r: r["sherbe"] is not None and r["sherbe"] >= 1,
    "STP ≤ −0,3 (Marín 2024)": lambda r: r["stp_marin"] is not None and r["stp_marin"] <= -0.3,
}
SUBSETS = {
    "todos": lambda r: True,
    "eventos A/B + nulos": lambda r: not r["is_event"] or r["reliability"] in ("A", "B"),
    "eventos A/B con revisión manual + nulos": lambda r: not r["is_event"] or (
        r["reliability"] in ("A", "B") and r.get("reliability_origin") == "manual"),
    "tornados (incl. a tierra) + nulos": lambda r: not r["is_event"] or r["kind"] in ("tornado", "tromba_a_tierra"),
    "trombas + nulos": lambda r: not r["is_event"] or r["kind"] == "tromba",
    # Comparación más exigente: solo días con algo de inestabilidad (eventos y nulos con MUCAPE > 0).
    "solo muestras con MUCAPE > 0": lambda r: r["mucape"] is not None and r["mucape"] > 0,
}


def summarize(rows: list[dict]) -> dict:
    out: dict = {"subconjuntos": {}}
    for sname, sf in SUBSETS.items():
        sub = [r for r in rows if sf(r)]
        block = {"n_eventos": sum(r["is_event"] for r in sub), "n_nulos": sum(not r["is_event"] for r in sub),
                 "datos_insuficientes": sum(r["icf"] is None for r in sub), "umbrales": {}, "roc": {}}
        valid = [r for r in sub if r["icf"] is not None]
        obs = [bool(r["is_event"]) for r in valid]
        for tname, tf in THRESHOLDS.items():
            block["umbrales"][tname] = contingency(obs, [tf(r) for r in valid])
        for cname, cf in SCORES.items():
            pairs = [(bool(r["is_event"]), cf(r)) for r in sub if cf(r) is not None]
            o, s = [p[0] for p in pairs], [p[1] for p in pairs]
            lo, hi = auc_ci(o, s)
            block["roc"][cname] = {"n": len(pairs), "AUC": auc(o, s), "IC95": [lo, hi]}
        block["curva_roc_icf"] = roc_points(obs, [r["icf"] for r in valid])
        out["subconjuntos"][sname] = block
    return out
