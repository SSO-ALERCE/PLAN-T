"""Open-Meteo Forecast API: GFS, ECMWF IFS e ICON con el modelo fijado explícitamente.

Fuente: https://open-meteo.com/en/docs (CC BY 4.0, https://open-meteo.com/en/licence).
La hora de inicialización se toma de meta.json del modelo y se comprueba antes y después de la
descarga: si cambió entre ambas lecturas, no se puede atribuir la respuesta a una corrida y se aborta.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

import httpx

from .http import get

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
META_URL = "https://api.open-meteo.com/data/{meta_id}/static/meta.json"


@dataclass(frozen=True)
class ModelSpec:
    model: str      # valor de `models=`
    meta_id: str    # carpeta de meta.json (verificada 2026-12-21)


MODELS: dict[str, ModelSpec] = {
    "gfs_global": ModelSpec("gfs_global", "ncep_gfs025"),
    "ecmwf_ifs025": ModelSpec("ecmwf_ifs025", "ecmwf_ifs025"),
    "icon_global": ModelSpec("icon_global", "dwd_icon"),
}

SURFACE_VARS: dict[str, str] = {  # variable Open-Meteo -> unidad esperada (con wind_speed_unit=ms)
    "temperature_2m": "°C",
    "dew_point_2m": "°C",
    "relative_humidity_2m": "%",
    "pressure_msl": "hPa",
    "surface_pressure": "hPa",
    "wind_speed_10m": "m/s",
    "wind_direction_10m": "°",
    "wind_gusts_10m": "m/s",
    "precipitation": "mm",
    "cape": "J/kg",
    "convective_inhibition": "J/kg",
    "lifted_index": "",
    "boundary_layer_height": "m",
}
UNIT_OVERRIDE = {"lifted_index": "°C"}  # Open-Meteo entrega unidad vacía; LI se expresa en K = °C de diferencia

LEVEL_VARS: dict[str, str] = {
    "temperature": "°C",
    "relative_humidity": "%",
    "wind_speed": "m/s",
    "wind_direction": "°",
    "geopotential_height": "m",
}
# Niveles con datos de GFS verificados el 2026-12-21. Para ECMWF/ICON se piden los mismos y se
# conservan solo los que traen datos (se registra cuáles).
LEVELS_HPA = [1000, 975, 950, 925, 900, 875, 850, 825, 800, 775, 750, 700, 650, 600, 550, 500, 400, 300, 250, 200]

NO_VARIABLE = "variable no provista por este modelo en Open-Meteo"
NULL_VALUE = "valor null en la respuesta de la fuente"


class RunChanged(RuntimeError):
    pass


@dataclass
class RunMeta:
    init_time: datetime
    available_time: datetime | None
    step_seconds: int
    meta_url: str


def fetch_meta(c: httpx.Client, spec: ModelSpec) -> RunMeta:
    url = META_URL.format(meta_id=spec.meta_id)
    d = get(c, url).json()
    avail = d.get("last_run_availability_time")
    return RunMeta(
        init_time=datetime.fromtimestamp(d["last_run_initialisation_time"], UTC),
        available_time=datetime.fromtimestamp(avail, UTC) if avail else None,
        step_seconds=int(d["temporal_resolution_seconds"]),
        meta_url=url,
    )


def build_params(spec: ModelSpec, lats: list[float], lons: list[float], forecast_days: int = 4) -> dict:
    level_vars = [f"{v}_{p}hPa" for v in LEVEL_VARS for p in LEVELS_HPA]
    return {
        "latitude": ",".join(f"{x:.5f}" for x in lats),
        "longitude": ",".join(f"{x:.5f}" for x in lons),
        "models": spec.model,
        "hourly": ",".join(list(SURFACE_VARS) + level_vars),
        "wind_speed_unit": "ms",
        "timezone": "GMT",
        "timeformat": "unixtime",
        "forecast_days": str(forecast_days),
    }


def fetch_forecast(c: httpx.Client, spec: ModelSpec, lats: list[float], lons: list[float]) -> tuple[list[dict], str]:
    params = build_params(spec, lats, lons)
    r = get(c, FORECAST_URL, params=params)
    data = r.json()
    if isinstance(data, dict):
        data = [data]
    if len(data) != len(lats):
        raise RuntimeError(f"Open-Meteo devolvió {len(data)} ubicaciones para {len(lats)} pedidas")
    return data, str(r.url)


MAX_LEAD_HOURS = 72


def native_steps(times_unix: list[int], init: datetime, step_seconds: int,
                 max_lead_h: int = MAX_LEAD_HOURS) -> list[int]:
    """Índices de las horas que pertenecen a esta corrida y a su resolución temporal nativa.

    - Se descartan horas anteriores a la inicialización: Open-Meteo las completa con corridas previas.
    - Se descartan horas intermedias cuando el modelo es de 3 h (p. ej. ECMWF IFS 0,25°): Open-Meteo las
      interpola y CLAUDE.md §1.1 prohíbe usar valores interpolados sin declararlo.
    """
    t0 = int(init.timestamp())
    return [i for i, t in enumerate(times_unix)
            if t0 <= t <= t0 + max_lead_h * 3600 and (t - t0) % step_seconds == 0]


def transform(location_ids: list[int], payloads: list[dict], run_id: int, init: datetime,
              step_seconds: int, surface_vars: dict[str, str] | None = None
              ) -> tuple[list[dict], list[dict], dict]:
    """Convierte la respuesta en filas de model_values y model_profiles.

    No se rellena ni interpola nada: un null de la fuente queda como null con su causa.
    Devuelve también un resumen (niveles usados, variables ausentes) para el registro de la ingesta.
    """
    values: list[dict] = []
    profiles: list[dict] = []
    summary: dict = {"levels_used": None, "absent_surface_vars": []}
    for loc_id, d in zip(location_ids, payloads, strict=True):
        keep = native_steps(d["hourly"]["time"], init, step_seconds)
        if not keep:
            raise RuntimeError("La respuesta no contiene horas de la corrida indicada")
        h = {k: [v[i] for i in keep] for k, v in d["hourly"].items()}
        units = d["hourly_units"]
        times = [datetime.fromtimestamp(t, UTC).isoformat() for t in h["time"]]
        glat, glon = d["latitude"], d["longitude"]

        for var, expected in (surface_vars or SURFACE_VARS).items():
            series = h.get(var)
            if series is None:
                raise RuntimeError(f"Variable {var} ausente en la respuesta")
            all_null = all(x is None for x in series)
            if not all_null and units.get(var, "") != expected:
                raise RuntimeError(f"Unidad inesperada para {var}: {units.get(var)!r} (esperada {expected!r})")
            if all_null and var not in summary["absent_surface_vars"]:
                summary["absent_surface_vars"].append(var)
            unit = UNIT_OVERRIDE.get(var, expected)
            for t, x in zip(times, series, strict=True):
                values.append({
                    "run_id": run_id, "location_id": loc_id, "valid_time": t, "variable": var,
                    "level_hpa": 0, "value": x, "unit": unit,
                    "missing_reason": None if x is not None else (NO_VARIABLE if all_null else NULL_VALUE),
                    "grid_lat": glat, "grid_lon": glon,
                })

        levels = [p for p in LEVELS_HPA if any(x is not None for x in h.get(f"temperature_{p}hPa", []))]
        for var, expected in LEVEL_VARS.items():
            for p in levels:
                k = f"{var}_{p}hPa"
                if units.get(k) not in (expected, None) and any(x is not None for x in h[k]):
                    raise RuntimeError(f"Unidad inesperada para {k}: {units.get(k)!r}")
        summary["levels_used"] = levels
        for i, t in enumerate(times):
            def col(var: str, i: int = i, h: dict = h, levels: list = levels) -> list:
                return [h[f"{var}_{p}hPa"][i] for p in levels]
            profiles.append({
                "run_id": run_id, "location_id": loc_id, "valid_time": t, "levels_hpa": levels,
                "temperature_c": col("temperature"), "relative_humidity": col("relative_humidity"),
                "wind_speed_ms": col("wind_speed"), "wind_direction_deg": col("wind_direction"),
                "geopotential_height_m": col("geopotential_height"), "grid_lat": glat, "grid_lon": glon,
            })
    return values, profiles, summary


def ingest_model(db, c: httpx.Client, model: str, result) -> str:
    """Descarga la última corrida del modelo si aún no está en la base. Devuelve un resumen."""
    spec = MODELS[model]
    before = fetch_meta(c, spec)
    existing = db.select("model_runs", {
        "select": "id", "source_id": "eq.open_meteo_forecast", "model": f"eq.{model}",
        "init_time": f"eq.{before.init_time.isoformat()}",
    })
    if existing:
        result.latest_data_time = before.init_time
        result.notes.append(f"{model}: corrida {before.init_time:%Y-%m-%dT%HZ} ya ingerida")
        return "sin cambios"

    locs = db.select("locations_v", {"select": "id,lat,lon", "active": "is.true", "order": "id"})
    if not locs:
        raise RuntimeError("No hay ubicaciones activas")
    payloads, request_url = fetch_forecast(c, spec, [l["lat"] for l in locs], [l["lon"] for l in locs])
    after = fetch_meta(c, spec)
    if after.init_time != before.init_time:
        raise RunChanged(f"La corrida de {model} cambió durante la descarga "
                         f"({before.init_time:%HZ} → {after.init_time:%HZ}); se reintentará en el próximo ciclo")

    run = db.insert_returning("model_runs", {
        "source_id": "open_meteo_forecast", "model": model, "init_time": before.init_time.isoformat(),
        "available_time": before.available_time.isoformat() if before.available_time else None,
        "meta_url": before.meta_url, "request_url": request_url,
        "native_step_seconds": before.step_seconds, "max_lead_hours": MAX_LEAD_HOURS,
        "fetched_at": datetime.now(UTC).isoformat(),
    })
    values, profiles, summary = transform([l["id"] for l in locs], payloads, run["id"], before.init_time,
                                         before.step_seconds)
    db.upsert("model_values", values, "run_id,location_id,valid_time,variable,level_hpa")
    db.upsert("model_profiles", profiles, "run_id,location_id,valid_time")
    result.rows_written += len(values) + len(profiles)
    result.latest_data_time = before.init_time
    note = (f"{model}: corrida {before.init_time:%Y-%m-%dT%HZ}, {len(locs)} puntos, "
            f"niveles {summary['levels_used']}, sin variable: {summary['absent_surface_vars'] or 'ninguna'}")
    result.notes.append(note)
    return note
