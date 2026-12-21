"""Escritura en Supabase a través de PostgREST con la service_role key (solo en servidor)."""
from __future__ import annotations

import json
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import httpx

from .http import USER_AGENT

SCHEMA = "sevt"


@dataclass
class Db:
    base_url: str  # p. ej. https://xxxx.supabase.co/rest/v1
    key: str

    @classmethod
    def from_env(cls) -> Db:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        if not url or not key:
            raise RuntimeError("Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY en el entorno")
        rest = os.environ.get("SUPABASE_REST_URL") or url.rstrip("/") + "/rest/v1"
        return cls(rest, key)

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=self.base_url,
            timeout=120,
            headers={
                "apikey": self.key,
                "Authorization": f"Bearer {self.key}",
                "Accept-Profile": SCHEMA,
                "Content-Profile": SCHEMA,
                "User-Agent": USER_AGENT,
            },
        )

    def select(self, table: str, params: dict[str, str]) -> list[dict]:
        with self._client() as c:
            r = c.get(f"/{table}", params=params)
            _check(r)
            return r.json()

    def insert_returning(self, table: str, row: dict) -> dict:
        with self._client() as c:
            r = c.post(f"/{table}", content=json.dumps(row, default=str),
                       headers={"Prefer": "return=representation", "Content-Type": "application/json"})
            _check(r)
            return r.json()[0]

    def upsert(self, table: str, rows: Sequence[dict], on_conflict: str, *, batch: int = 2000,
               returning: bool = False, ignore_duplicates: bool = False) -> list[dict]:
        out: list[dict] = []
        resolution = "ignore-duplicates" if ignore_duplicates else "merge-duplicates"
        prefer = f"resolution={resolution},return={'representation' if returning else 'minimal'}"
        with self._client() as c:
            for chunk in _chunks(rows, batch):
                r = c.post(f"/{table}", params={"on_conflict": on_conflict},
                           content=json.dumps(chunk, default=str),
                           headers={"Prefer": prefer, "Content-Type": "application/json"})
                _check(r)
                if returning:
                    out.extend(r.json())
        return out

    def patch(self, table: str, match: dict[str, str], values: dict) -> None:
        with self._client() as c:
            r = c.patch(f"/{table}", params=match, content=json.dumps(values, default=str),
                        headers={"Content-Type": "application/json"})
            _check(r)

    def rpc(self, fn: str, args: dict | None = None):
        with self._client() as c:
            r = c.post(f"/rpc/{fn}", content=json.dumps(args or {}), headers={"Content-Type": "application/json"})
            _check(r)
            return r.json() if r.content else None


def _check(r: httpx.Response) -> None:
    if r.status_code >= 400:
        raise RuntimeError(f"PostgREST {r.status_code} en {r.request.method} {r.request.url.path}: {r.text[:500]}")


def _chunks(rows: Sequence[dict], n: int) -> Iterable[list[dict]]:
    for i in range(0, len(rows), n):
        yield list(rows[i : i + n])
