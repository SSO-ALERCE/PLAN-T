"""Registro de cada ingesta en sevt.ingest_runs y recálculo de sevt.source_status."""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime

from .db import Db

_SECRET_PARAMS = re.compile(r"(token|usuario|apikey|key)=[^&\s]+", re.I)


def sanitize(msg: str) -> str:
    """Quita credenciales de URLs antes de guardar un error (source_status es de lectura pública)."""
    return _SECRET_PARAMS.sub(r"\1=***", msg)[:1000]


@dataclass
class RunResult:
    rows_written: int = 0
    latest_data_time: datetime | None = None
    notes: list[str] = field(default_factory=list)


def github_run_url() -> str | None:
    server, repo, run = (os.environ.get(k) for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    return f"{server}/{repo}/actions/runs/{run}" if server and repo and run else None


@contextmanager
def ingest_run(db: Db, source_id: str, job: str):
    row = db.insert_returning("ingest_runs", {
        "source_id": source_id, "job": job, "started_at": datetime.now(UTC).isoformat(),
        "github_run_url": github_run_url(),
    })
    result = RunResult()
    try:
        yield result
    except Exception as e:
        db.patch("ingest_runs", {"id": f"eq.{row['id']}"}, {
            "finished_at": datetime.now(UTC).isoformat(), "ok": False,
            "rows_written": result.rows_written, "error": sanitize(f"{type(e).__name__}: {e}"),
        })
        db.rpc("refresh_source_status")
        raise
    else:
        db.patch("ingest_runs", {"id": f"eq.{row['id']}"}, {
            "finished_at": datetime.now(UTC).isoformat(), "ok": True,
            "rows_written": result.rows_written,
            "latest_data_time": result.latest_data_time.isoformat() if result.latest_data_time else None,
            "error": "; ".join(result.notes)[:1000] or None,
        })
        db.rpc("refresh_source_status")
