"""Parámetros convectivos desde un perfil vertical, con convención del hemisferio sur.

Referencias (ver docs/METHODOLOGY.md):
- Marín et al. (2024), MWR 152(8):1803–1819, doi:10.1175/MWR-D-23-0249.1 — STP (Coffer et al. 2019 con
  SRH 0–500 m Bunkers left-mover) y SHERBE con EBSMU para Chile; umbrales SHERBE ≥ 1 y STP ≤ −0,3.
- SPC Mesoanalysis help (STP efectivo, SCP, SHERBE): https://www.spc.noaa.gov/exper/mesoanalysis/help/
- Sherburn y Parker (2014) — SHERBE (normalizaciones 5,2 / 5,6 K/km y 27 m/s).

Convención de signo: en el hemisferio sur la rotación ciclónica es horaria y la helicidad ciclónica es
NEGATIVA. Se usa el movimiento Bunkers left-mover. Las SRH se guardan con su signo físico; el STP se
calcula con SRH con signo (resultado negativo = favorable en el HS), como Marín et al. (2024).

Nada se rellena: si un parámetro no puede calcularse, su valor es None y `missing[param]` dice por qué.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field

import metpy.calc as mpcalc
import numpy as np
from metpy.units import units

ALGORITHM_VERSION = "params-v1"


@dataclass
class Profile:
    """Perfil ordenado de superficie hacia arriba (presión decreciente)."""
    pressure_hpa: np.ndarray
    height_agl_m: np.ndarray
    temperature_c: np.ndarray
    dewpoint_c: np.ndarray
    u_ms: np.ndarray
    v_ms: np.ndarray
    levels_below_1km: int = 0
    notes: list[str] = field(default_factory=list)


@dataclass
class Result:
    values: dict[str, float | None]
    missing: dict[str, str]
    profile_levels: int
    levels_below_1km: int
    algorithm_version: str = ALGORITHM_VERSION


def wind_components(speed_ms: np.ndarray, direction_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    u, v = mpcalc.wind_components(np.asarray(speed_ms) * units("m/s"), np.asarray(direction_deg) * units.degree)
    return u.m_as("m/s"), v.m_as("m/s")


RD, G = 287.05, 9.80665


def build_profile(*, levels_hpa, temperature_c, relative_humidity, wind_speed_ms, wind_direction_deg,
                  geopotential_height_m, surface_pressure_hpa, t2m_c, td2m_c,
                  wind10_speed_ms, wind10_dir_deg) -> Profile:
    """Une superficie (2 m / 10 m) y niveles de presión sobre el terreno del modelo.

    - Se descartan niveles con presión >= presión de superficie (bajo el terreno del modelo).
    - Se descartan niveles con cualquier variable nula (se registra en notes; no se interpola el faltante).
    - La altura del terreno del modelo se obtiene con la ecuación hipsométrica entre la superficie y el
      nivel de presión más bajo disponible, con la temperatura media de ambos (cálculo declarado).
    """
    notes: list[str] = []
    if any(x is None for x in (surface_pressure_hpa, t2m_c, td2m_c, wind10_speed_ms, wind10_dir_deg)):
        raise ValueError("faltan variables de superficie para construir el perfil")
    rows = []
    for i, p in enumerate(levels_hpa):
        vals = (temperature_c[i], relative_humidity[i], wind_speed_ms[i], wind_direction_deg[i],
                geopotential_height_m[i])
        if any(x is None for x in vals):
            notes.append(f"nivel {p} hPa descartado: valor nulo en la fuente")
            continue
        if p >= surface_pressure_hpa:
            continue  # bajo la superficie del modelo
        rows.append((float(p), float(vals[4]), *vals[:4]))
    if not rows:
        raise ValueError("ningún nivel de presión sobre la superficie")
    rows.sort(key=lambda r: -r[0])
    p1, z1, t1 = rows[0][0], rows[0][1], rows[0][2]
    t_mean_k = (t2m_c + t1) / 2 + 273.15
    z_sfc = z1 - RD * t_mean_k / G * math.log(surface_pressure_hpa / p1)
    rows = [(r[0], r[1] - z_sfc, *r[2:]) for r in rows if r[1] - z_sfc > 0]
    p = np.array([surface_pressure_hpa] + [r[0] for r in rows])
    z = np.array([0.0] + [r[1] for r in rows])
    t = np.array([t2m_c] + [r[2] for r in rows])
    rh = np.array([None] + [r[3] for r in rows], dtype=object)
    td_levels = mpcalc.dewpoint_from_relative_humidity(
        np.array([r[2] for r in rows]) * units.degC,
        np.clip(np.array([r[3] for r in rows], float), 1, 100) * units.percent,
    ).m_as("degC") if rows else np.array([])
    td = np.concatenate([[td2m_c], td_levels])
    spd = np.array([wind10_speed_ms] + [r[4] for r in rows], float)
    wd = np.array([wind10_dir_deg] + [r[5] for r in rows], float)
    u, v = wind_components(spd, wd)
    del rh
    return Profile(p, z, t, np.minimum(td, t), u, v, int(((z > 0) & (z <= 1000)).sum()), notes)


def _interp(z_target: float, z: np.ndarray, x: np.ndarray) -> float | None:
    if z_target < z[0] or z_target > z[-1]:
        return None
    return float(np.interp(z_target, z, x))


def _shear(prof: Profile, z_bot: float, z_top: float) -> float | None:
    ub, vb = _interp(z_bot, prof.height_agl_m, prof.u_ms), _interp(z_bot, prof.height_agl_m, prof.v_ms)
    ut, vt = _interp(z_top, prof.height_agl_m, prof.u_ms), _interp(z_top, prof.height_agl_m, prof.v_ms)
    if None in (ub, vb, ut, vt):
        return None
    return math.hypot(ut - ub, vt - vb)


def _mean_wind(prof: Profile, z_bot: float, z_top: float, n: int = 11) -> tuple[float, float] | None:
    zs = np.linspace(z_bot, z_top, n)
    us = [_interp(zz, prof.height_agl_m, prof.u_ms) for zz in zs]
    vs = [_interp(zz, prof.height_agl_m, prof.v_ms) for zz in zs]
    if None in us or None in vs:
        return None
    return float(np.mean(us)), float(np.mean(vs))


def compute(prof: Profile) -> Result:
    vals: dict[str, float | None] = {}
    missing: dict[str, str] = {}
    p = prof.pressure_hpa * units.hPa
    t = prof.temperature_c * units.degC
    td = prof.dewpoint_c * units.degC
    z = prof.height_agl_m
    zq = z * units.m
    u = prof.u_ms * units("m/s")
    v = prof.v_ms * units("m/s")

    def put(name: str, fn, reason_if_fail: str = "no calculable con este perfil"):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                val = fn()
            if val is None or (isinstance(val, float) and not math.isfinite(val)):
                vals[name] = None
                missing[name] = reason_if_fail
            else:
                vals[name] = float(val)
        except Exception as e:  # el error se declara; no se sustituye por un valor
            vals[name] = None
            missing[name] = f"{reason_if_fail}: {type(e).__name__}"

    if z[-1] < 6000:
        missing["perfil"] = f"perfil hasta {z[-1]:.0f} m sobre el terreno"

    # --- Inestabilidad ---
    put("sbcape", lambda: mpcalc.surface_based_cape_cin(p, t, td)[0].m_as("J/kg"))
    put("sbcin", lambda: mpcalc.surface_based_cape_cin(p, t, td)[1].m_as("J/kg"))
    put("mlcape", lambda: mpcalc.mixed_layer_cape_cin(p, t, td, depth=100 * units.hPa)[0].m_as("J/kg"))
    put("mlcin", lambda: mpcalc.mixed_layer_cape_cin(p, t, td, depth=100 * units.hPa)[1].m_as("J/kg"))
    put("mucape", lambda: mpcalc.most_unstable_cape_cin(p, t, td)[0].m_as("J/kg"))
    put("mucin", lambda: mpcalc.most_unstable_cape_cin(p, t, td)[1].m_as("J/kg"))

    def ml_lcl():
        p0, t0, td0 = mpcalc.mixed_parcel(p, t, td, depth=100 * units.hPa)
        lcl_p, _ = mpcalc.lcl(p0, t0, td0)
        return float(np.interp(-lcl_p.m_as("hPa"), -prof.pressure_hpa, z))
    put("mllcl_m", ml_lcl)

    def sb_lcl():
        lcl_p, _ = mpcalc.lcl(p[0], t[0], td[0])
        return float(np.interp(-lcl_p.m_as("hPa"), -prof.pressure_hpa, z))
    put("sblcl_m", sb_lcl)

    # --- Gradientes térmicos ---
    def lr03():
        t3 = _interp(3000, z, prof.temperature_c)
        return None if t3 is None else (prof.temperature_c[0] - t3) / 3.0
    put("lr03_c_km", lr03, "perfil no alcanza 3 km")

    def lr75():
        if prof.pressure_hpa.min() > 500 or prof.pressure_hpa.max() < 700:
            return None
        lp = -np.log(prof.pressure_hpa)
        t7 = np.interp(-math.log(700), lp, prof.temperature_c)
        t5 = np.interp(-math.log(500), lp, prof.temperature_c)
        z7, z5 = np.interp(-math.log(700), lp, z), np.interp(-math.log(500), lp, z)
        return (t7 - t5) / ((z5 - z7) / 1000.0)
    put("lr75_c_km", lr75, "perfil sin 700–500 hPa")

    # --- Cizalladura ---
    put("bwd01_ms", lambda: _shear(prof, 0, 1000), "perfil no alcanza 1 km")
    put("bwd03_ms", lambda: _shear(prof, 0, 3000), "perfil no alcanza 3 km")
    put("bwd06_ms", lambda: _shear(prof, 0, 6000), "perfil no alcanza 6 km")

    # --- Movimiento de tormenta (Bunkers left-mover, HS) y helicidad con signo ---
    storm = None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _, left, _ = mpcalc.bunkers_storm_motion(p, u, v, zq)
        storm = (left[0].m_as("m/s"), left[1].m_as("m/s"))
        vals["bunkers_left_u_ms"], vals["bunkers_left_v_ms"] = float(storm[0]), float(storm[1])
    except Exception as e:
        vals["bunkers_left_u_ms"] = vals["bunkers_left_v_ms"] = None
        missing["bunkers_left_u_ms"] = missing["bunkers_left_v_ms"] = f"Bunkers no calculable: {type(e).__name__}"

    for name, depth in (("srh0500", 500), ("srh01", 1000), ("srh03", 3000)):
        if storm is None:
            vals[name] = None
            missing[name] = "sin movimiento de tormenta"
            continue
        su, sv = storm[0] * units("m/s"), storm[1] * units("m/s")
        put(name, lambda depth=depth, su=su, sv=sv: mpcalc.storm_relative_helicity(
            zq, u, v, depth * units.m, storm_u=su, storm_v=sv)[2].m_as("m^2/s^2")
            if z[-1] >= depth else None, f"perfil no alcanza {depth} m")

    # --- EBSMU (Marín et al. 2024, Tabla 2): cizalladura desde el nivel de la parcela más inestable
    #     hasta 40–60 % de la altura del nivel de equilibrio. Implementación: vector entre el viento en el
    #     nivel de origen MU y el viento medio de la capa 40–60 % EL. [CONFIRMAR contra el código de thundeR]
    def ebsmu():
        if not vals.get("mucape"):
            return 0.0  # sin flotabilidad no hay capa efectiva
        p_mu, t_mu, td_mu, idx = mpcalc.most_unstable_parcel(p, t, td)
        prof_mu = mpcalc.parcel_profile(p[idx:], t_mu, td_mu)
        el_p, _ = mpcalc.el(p[idx:], t[idx:], td[idx:], prof_mu)
        if np.isnan(el_p.m):
            return 0.0
        z_el = float(np.interp(-el_p.m_as("hPa"), -prof.pressure_hpa, z))
        z_mu = float(z[idx])
        mean = _mean_wind(prof, z_mu + 0.4 * (z_el - z_mu), z_mu + 0.6 * (z_el - z_mu))
        if mean is None:
            return None
        return math.hypot(mean[0] - prof.u_ms[idx], mean[1] - prof.v_ms[idx])
    put("ebsmu_ms", ebsmu, "capa efectiva MU no calculable")

    # --- Compuestos ---
    vals["sherbe"], vals["stp_marin"] = None, None
    if None not in (vals.get("lr03_c_km"), vals.get("lr75_c_km"), vals.get("ebsmu_ms")):
        vals["sherbe"] = (vals["ebsmu_ms"] / 27.0) * (vals["lr03_c_km"] / 5.2) * (vals["lr75_c_km"] / 5.6)
    else:
        missing["sherbe"] = "falta LR03, LR75 o EBSMU"
    stp_inputs = ("mlcape", "mllcl_m", "srh0500", "ebsmu_ms", "mlcin")
    if all(vals.get(k) is not None for k in stp_inputs):
        vals["stp_marin"] = stp_marin(vals["mlcape"], vals["mllcl_m"], vals["srh0500"], vals["ebsmu_ms"], vals["mlcin"])
    else:
        missing["stp_marin"] = "falta MLCAPE, MLLCL, SRH500, EBSMU o MLCIN"

    if prof.levels_below_1km < 3:
        missing["resolucion_vertical"] = (f"solo {prof.levels_below_1km} niveles bajo 1 km: SRH 0–500 m y "
                                          "cizalladura 0–1 km con incertidumbre alta")
    return Result(vals, missing, len(z), prof.levels_below_1km)


def stp_marin(mlcape: float, mllcl: float, srh500: float, ebsmu: float, mlcin: float) -> float:
    """STP de Marín et al. (2024, Ec. 2), con SRH 0–500 m Bunkers left-mover CON SIGNO.

    Términos: LCL = 1 si < 1000 m, 0 si > 2000 m; CIN = 1 si > −50, 0 si < −200 J/kg;
    EBSMU limitado a 1,5 si > 30 m/s y 0 si < 12,5 m/s. Valores negativos = entorno ciclónico en el HS.
    """
    t_cape = mlcape / 1500.0
    t_lcl = 1.0 if mllcl < 1000 else 0.0 if mllcl > 2000 else (2000.0 - mllcl) / 1000.0
    t_srh = srh500 / 75.0
    t_shr = 0.0 if ebsmu < 12.5 else 1.5 if ebsmu > 30 else ebsmu / 20.0
    t_cin = 1.0 if mlcin > -50 else 0.0 if mlcin < -200 else (200.0 + mlcin) / 150.0
    return t_cape * t_lcl * t_srh * t_shr * t_cin
