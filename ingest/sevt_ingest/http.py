"""Cliente HTTP con reintentos acotados. Nunca reintenta en bucle ante HTTP 429 (cuota)."""
from __future__ import annotations

import time

import httpx

# Identificador genérico: no se envían datos personales a servicios externos.
USER_AGENT = "sevt-los-lagos/0.1 (sistema experimental de vigilancia; ingesta programada)"


class QuotaExceeded(RuntimeError):
    """La fuente respondió HTTP 429: se registra como fallo y no se insiste."""


def client(timeout: float = 60.0) -> httpx.Client:
    return httpx.Client(timeout=timeout, headers={"User-Agent": USER_AGENT}, follow_redirects=True)


def get(c: httpx.Client, url: str, *, params: dict | None = None, attempts: int = 3) -> httpx.Response:
    delay = 5.0
    last: Exception | None = None
    for i in range(attempts):
        try:
            r = c.get(url, params=params)
        except httpx.TransportError as e:  # red: reintentar con espera creciente
            last = e
        else:
            if r.status_code == 429:
                reason = _reason(r)
                raise QuotaExceeded(f"HTTP 429 en {r.url.host}: {reason}")
            if r.status_code < 500:
                r.raise_for_status()
                return r
            last = httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
        if i < attempts - 1:
            time.sleep(delay)
            delay *= 3
    assert last is not None
    raise last


def _reason(r: httpx.Response) -> str:
    try:
        return str(r.json().get("reason", ""))[:200]
    except ValueError:
        return r.text[:200]
