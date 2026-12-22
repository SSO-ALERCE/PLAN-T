"""Genera las tablas de resultados de docs/VALIDATION.md desde retro_summary.json (sin editar números a mano)."""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _f(x, d=2):
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def render(summary: dict) -> str:
    m = summary["muestra"]
    out = [
        "<!-- Generado por `python -m sevt_engine.report docs/validation/retro_summary.json`. No editar a mano. -->",
        "",
        f"- Eventos: **{m['eventos']}** · días sin evento: **{m['dias_sin_evento']}** · semilla {m['semilla']} · "
        f"{m['nulos_por_evento']} días sin evento por evento.",
        f"- Configuración: `{m['config']}` / `{m['params']}` · ERA5 hasta {m['era5_valid_time_stop']} "
        f"(ERA5T hasta {m['era5_valid_time_stop_era5t']}) · generado {m['generado'][:16].replace('T', ' ')} UTC.",
        f"- Registros del dominio excluidos: {len(m['excluidos'])} (motivos en `retro_summary.json`).",
        f"- Confiabilidad con revisión manual: {m.get('confiabilidad_manual', 0)} de {m['eventos']} eventos "
        "(el resto, clasificación automática provisional).",
        "",
    ]
    for name, b in summary["subconjuntos"].items():
        out += [f"### Subconjunto: {name}", "",
                f"{b['n_eventos']} eventos y {b['n_nulos']} días sin evento; "
                f"{b['datos_insuficientes']} muestras con datos insuficientes "
                "(excluidas de las tablas por umbral).", "",
                "| Criterio | a | b | c | d | POD | FAR* | CSI | Sesgo |", "|---|---|---|---|---|---|---|---|---|"]
        for t, c in b["umbrales"].items():
            out.append(f"| {t} | {c['a']} | {c['b']} | {c['c']} | {c['d']} | {_f(c['POD'])} | {_f(c['FAR'])} | "
                       f"{_f(c['CSI'])} | {_f(c['sesgo'])} |")
        out += ["", "| Puntaje | n | AUC | IC 95 % (bootstrap) |", "|---|---|---|---|"]
        for s, r in b["roc"].items():
            lo, hi = r["IC95"]
            out.append(f"| {s} | {r['n']} | {_f(r['AUC'])} | {_f(lo)}–{_f(hi)} |")
        out.append("")
    out.append("\\* FAR depende de la proporción eventos/días sin evento fijada en la muestra (1:"
               f"{m['nulos_por_evento']}); no es la tasa de falsas alarmas operativa.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    print(render(json.loads(Path(args[0]).read_text())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
