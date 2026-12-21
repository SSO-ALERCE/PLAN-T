"""Lectura puntual de ARCO-ERA5 (Google Cloud, Zarr v2, acceso anónimo) sin xarray: se descarga el bloque de una
hora, se descomprime (blosc) y se extrae el punto de grilla más cercano. No se interpola en el espacio ni en el tiempo.

Fuente y licencia: docs/SOURCES.md §5. Atribución: Copernicus Climate Change Service (ERA5).
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx
import numcodecs
import numpy as np

STORE = "https://storage.googleapis.com/gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3"
EPOCH = datetime(1900, 1, 1, tzinfo=UTC)
LEVEL_VARS = ("temperature", "specific_humidity", "u_component_of_wind", "v_component_of_wind", "geopotential")
SURFACE_VARS = ("2m_temperature", "2m_dewpoint_temperature", "10m_u_component_of_wind", "10m_v_component_of_wind",
                "surface_pressure", "mean_sea_level_pressure")
NLAT, NLON, NLEV = 721, 1440, 37
G = 9.80665
ATTRIBUTION = ("Contiene información modificada del Copernicus Climate Change Service (ERA5, vía ARCO-ERA5 de "
               "Google Research). Ni la Comisión Europea ni el ECMWF son responsables del uso de esta información.")


def time_index(t: datetime) -> int:
    if t.minute or t.second or t.tzinfo is None:
        raise ValueError("Se requiere una hora UTC exacta (ERA5 es horario; no se interpola)")
    return int((t - EPOCH).total_seconds() // 3600)


def grid_index(lat: float, lon: float) -> tuple[int, int, float, float]:
    """Punto de grilla más cercano (latitud 90 → −90, longitud 0 → 359,75)."""
    i = int(round((90.0 - lat) / 0.25))
    j = int(round((lon % 360.0) / 0.25)) % NLON
    return i, j, 90.0 - 0.25 * i, ((0.25 * j + 180) % 360) - 180


@dataclass
class Era5Reader:
    cache_dir: Path | None = None   # caché de puntos extraídos (JSON pequeño), no de campos globales
    retries: int = 4

    def __post_init__(self):
        self._codec = numcodecs.Blosc()
        self._client = httpx.Client(timeout=180, headers={"User-Agent": "sevt-engine/0.1 (retroanalisis)"})
        meta = json.loads(self._get(f"{STORE}/.zattrs"))
        self.valid_time_stop = meta.get("valid_time_stop")
        self.valid_time_stop_era5t = meta.get("valid_time_stop_era5t")
        self.levels = np.frombuffer(self._codec.decode(self._get(f"{STORE}/level/0")), "<i8").astype(int).tolist()
        if len(self.levels) != NLEV:
            raise RuntimeError(f"Se esperaban {NLEV} niveles y el almacén declara {len(self.levels)}")

    def _get(self, url: str) -> bytes:
        for k in range(self.retries):
            try:
                r = self._client.get(url)
                if r.status_code == 200:
                    return r.content
                if r.status_code == 404:
                    raise FileNotFoundError(url)
                raise RuntimeError(f"HTTP {r.status_code} en {url}")
            except (httpx.TransportError, RuntimeError):
                if k == self.retries - 1:
                    raise
                time.sleep(2 ** k)
        raise RuntimeError("inalcanzable")

    def _field(self, var: str, t: datetime) -> np.ndarray:
        ti = time_index(t)
        key = f"{ti}.0.0.0" if var in LEVEL_VARS else f"{ti}.0.0"
        shape = (NLEV, NLAT, NLON) if var in LEVEL_VARS else (NLAT, NLON)
        return np.frombuffer(self._codec.decode(self._get(f"{STORE}/{var}/{key}")), "<f4").reshape(shape)

    def points(self, t: datetime, pts: list[tuple[str, float, float]], *, levels: bool = True) -> dict[str, dict]:
        """Extrae, para cada (id, lat, lon), las variables de superficie y (si levels) el perfil en la hora t.
        Cada campo global se descarga una sola vez por hora y se descarta tras extraer los puntos."""
        out: dict[str, dict] = {}
        todo = []
        for pid, lat, lon in pts:
            cached = self._cache_get(t, pid, levels)
            if cached is not None:
                out[pid] = cached
            else:
                todo.append((pid, lat, lon))
        if not todo:
            return out
        idx = {pid: grid_index(lat, lon) for pid, lat, lon in todo}
        rec: dict[str, dict] = {pid: {"grid_lat": g[2], "grid_lon": g[3], "valid_time": t.isoformat()}
                                for pid, g in idx.items()}
        for var in SURFACE_VARS + (LEVEL_VARS if levels else ()):
            f = self._field(var, t)
            for pid, (i, j, _, _) in idx.items():
                val = f[:, i, j] if f.ndim == 3 else f[i, j]
                rec[pid][var] = val.astype(float).tolist() if f.ndim == 3 else float(val)
            del f
        for pid, r in rec.items():
            if levels:
                r["levels_hpa"] = self.levels
            self._cache_put(t, pid, levels, r)
            out[pid] = r
        return out

    def _cache_path(self, t: datetime, pid: str, levels: bool) -> Path | None:
        if not self.cache_dir:
            return None
        return self.cache_dir / f"{t:%Y%m%dT%H}_{pid}_{'L' if levels else 'S'}.json"

    def _cache_get(self, t, pid, levels):
        p = self._cache_path(t, pid, levels)
        return json.loads(p.read_text()) if p and p.exists() else None

    def _cache_put(self, t, pid, levels, rec):
        p = self._cache_path(t, pid, levels)
        if p:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(rec))


def to_profile_inputs(rec: dict) -> dict:
    """Convierte un registro ERA5 a los argumentos de params.build_profile (unidades del motor).
    HR se obtiene de la humedad específica con MetPy (cálculo declarado)."""
    import metpy.calc as mpcalc
    from metpy.units import units

    p = np.array(rec["levels_hpa"], float)
    t_k = np.array(rec["temperature"], float)
    q = np.array(rec["specific_humidity"], float)
    rh = mpcalc.relative_humidity_from_specific_humidity(p * units.hPa, t_k * units.K, q * units("kg/kg"))
    u, v = np.array(rec["u_component_of_wind"]), np.array(rec["v_component_of_wind"])
    spd, wd = np.hypot(u, v), (np.degrees(np.arctan2(-u, -v)) % 360)
    u10, v10 = rec["10m_u_component_of_wind"], rec["10m_v_component_of_wind"]
    return dict(
        levels_hpa=p.tolist(), temperature_c=(t_k - 273.15).tolist(),
        relative_humidity=np.clip(rh.m_as("percent"), 0, 100).tolist(),
        wind_speed_ms=spd.tolist(), wind_direction_deg=wd.tolist(),
        geopotential_height_m=(np.array(rec["geopotential"]) / G).tolist(),
        surface_pressure_hpa=rec["surface_pressure"] / 100.0, t2m_c=rec["2m_temperature"] - 273.15,
        td2m_c=rec["2m_dewpoint_temperature"] - 273.15, wind10_speed_ms=math.hypot(u10, v10),
        wind10_dir_deg=math.degrees(math.atan2(-u10, -v10)) % 360)
