// Perfil vertical para Skew-T e hodógrafo. Funciones puras; se usan solo niveles que la fuente entregó
// (sin interpolar). Mismas convenciones que engine/sevt_engine/params.py.

export interface ProfileRow {
  run_id: number; location_id: number; valid_time: string; levels_hpa: number[];
  temperature_c: (number | null)[]; relative_humidity: (number | null)[]; wind_speed_ms: (number | null)[];
  wind_direction_deg: (number | null)[]; geopotential_height_m: (number | null)[];
}
export interface SurfaceAtTime {
  surface_pressure: number | null; temperature_2m: number | null; dew_point_2m: number | null;
  wind_speed_10m: number | null; wind_direction_10m: number | null;
}
export interface Level { p: number; z: number | null; t: number; td: number; u: number; v: number; surface: boolean }

/** Td desde T y HR (presión de vapor de Bolton 1980). Difiere < 0,05 °C de MetPy 1.7.1; solo para el gráfico:
 *  los parámetros del índice se calculan en el motor con MetPy. */
export function dewpoint(tC: number, rh: number): number {
  const es = 6.112 * Math.exp((17.67 * tC) / (tC + 243.5));
  const e = (Math.min(Math.max(rh, 1), 100) / 100) * es;
  const g = Math.log(e / 6.112);
  return Math.min((243.5 * g) / (17.67 - g), tC);
}

/** Componentes u, v (m/s) desde velocidad y dirección meteorológica (de dónde sopla). */
export function windUV(speed: number, dirDeg: number): [number, number] {
  const r = (dirDeg * Math.PI) / 180;
  return [-speed * Math.sin(r), -speed * Math.cos(r)];
}

/** Niveles sobre la superficie del modelo, ordenados de abajo hacia arriba. Se descarta el nivel con algún nulo. */
export function buildLevels(prof: ProfileRow, sfc: SurfaceAtTime): { levels: Level[]; dropped: number } {
  const ps = sfc.surface_pressure;
  const out: Level[] = [];
  let dropped = 0;
  if (ps !== null && sfc.temperature_2m !== null && sfc.dew_point_2m !== null && sfc.wind_speed_10m !== null
      && sfc.wind_direction_10m !== null) {
    const [u, v] = windUV(sfc.wind_speed_10m, sfc.wind_direction_10m);
    out.push({ p: ps, z: null, t: sfc.temperature_2m, td: Math.min(sfc.dew_point_2m, sfc.temperature_2m), u, v, surface: true });
  }
  prof.levels_hpa.forEach((p, i) => {
    const t = prof.temperature_c[i], rh = prof.relative_humidity[i], s = prof.wind_speed_ms[i],
      d = prof.wind_direction_deg[i], z = prof.geopotential_height_m[i];
    if (t === null || rh === null || s === null || d === null || z === null) { dropped++; return; }
    if (ps !== null && p >= ps) return; // bajo el terreno del modelo
    const [u, v] = windUV(s, d);
    out.push({ p, z, t, td: dewpoint(t, rh), u, v, surface: false });
  });
  out.sort((a, b) => b.p - a.p);
  return { levels: out, dropped };
}

// Geometría del Skew-T: eje y en log p (1050–100 hPa), isotermas inclinadas 45°.
export const SKEW = { pBottom: 1050, pTop: 100, tMin: -40, tMax: 50 };
export function skewXY(tC: number, p: number, w: number, h: number): [number, number] {
  const y = (h * Math.log(SKEW.pBottom / p)) / Math.log(SKEW.pBottom / SKEW.pTop);
  const x = ((tC - SKEW.tMin) / (SKEW.tMax - SKEW.tMin)) * w + y; // inclinación: 1 px de x por px de altura
  return [x, h - y];
}
