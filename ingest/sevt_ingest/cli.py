"""Punto de entrada para GitHub Actions: `python -m sevt_ingest <tarea>`."""
from __future__ import annotations

import argparse
import sys

from . import goes_glm, open_meteo, uwyo
from .db import Db
from .http import client
from .runlog import ingest_run


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="sevt-ingest")
    sub = p.add_subparsers(dest="task", required=True)
    m = sub.add_parser("models", help="Open-Meteo: última corrida de cada modelo si es nueva")
    m.add_argument("--model", action="append", choices=sorted(open_meteo.MODELS),
                   help="Modelo a ingerir (repetible). Por defecto, todos.")
    sub.add_parser("glm", help="GOES-19 GLM: conteo de flashes en las dos últimas ventanas de 15 min")
    sub.add_parser("sounding", help="Radiosondeo UWyo 85799")
    sub.add_parser("status", help="Recalcula sevt.source_status")
    sub.add_parser("prune", help="Aplica la política de retención de datos de modelos")
    args = p.parse_args(argv)

    db = Db.from_env()
    failures = 0
    with client() as c:
        if args.task == "models":
            for model in args.model or list(open_meteo.MODELS):
                try:
                    with ingest_run(db, "open_meteo_forecast", f"models:{model}") as r:
                        print(open_meteo.ingest_model(db, c, model, r))
                except Exception as e:  # un modelo caído no detiene a los demás
                    failures += 1
                    print(f"[error] {model}: {e}", file=sys.stderr)
        elif args.task == "glm":
            with ingest_run(db, "goes19_glm", "glm") as r:
                goes_glm.ingest(db, c, r)
                print(f"GLM: {r.rows_written} filas; {'; '.join(r.notes) or 'ventanas completas'}")
        elif args.task == "sounding":
            with ingest_run(db, "uwyo_sounding", "sounding") as r:
                uwyo.ingest(db, c, r)
                print(f"Sondeo: {r.rows_written} filas; último {r.latest_data_time}")
        elif args.task == "status":
            db.rpc("refresh_source_status")
        elif args.task == "prune":
            db.rpc("prune_model_data", {"keep_days": 10})
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
