// Utilidades de presentación. No crean datos: solo formatean lo que viene de la base.

export const TZ_CHILE = "America/Santiago";

export function fmtTime(iso: string | null | undefined, tz: string = TZ_CHILE): string {
  if (!iso) return "Sin dato";
  const d = new Date(iso);
  return new Intl.DateTimeFormat("es-CL", {
    timeZone: tz, day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false,
  }).format(d);
}

export function fmtBoth(iso: string | null | undefined): string {
  if (!iso) return "Sin dato";
  return `${fmtTime(iso)} hora de Chile · ${fmtTime(iso, "UTC")} UTC`;
}

export function fmtNumber(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "Sin dato";
  return new Intl.NumberFormat("es-CL", { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(v);
}

/** Edad de un dato en texto corto ("hace 2 h 5 min"). */
export function fmtAge(iso: string | null | undefined, now: Date = new Date()): string {
  if (!iso) return "Sin dato";
  const mins = Math.round((now.getTime() - new Date(iso).getTime()) / 60000);
  if (mins < 0) return "en el futuro";
  if (mins < 60) return `hace ${mins} min`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  if (h < 48) return m ? `hace ${h} h ${m} min` : `hace ${h} h`;
  return `hace ${Math.floor(h / 24)} d`;
}

/** Duración de un intervalo PostgreSQL ("07:42:06.78" o "1 day 02:00:00") en horas. */
export function intervalHours(interval: string | null | undefined): number | null {
  if (!interval) return null;
  const m = interval.match(/(?:(\d+) days?\s*)?(-)?(\d+):(\d+):(\d+(?:\.\d+)?)/);
  if (!m) return null;
  const days = m[1] ? Number(m[1]) : 0;
  const sign = m[2] ? -1 : 1;
  return days * 24 + sign * (Number(m[3]) + Number(m[4]) / 60 + Number(m[5]) / 3600);
}

export type LiveStatus = "operativa" | "degradada" | "caida" | "sin_ingesta" | "pendiente";

export const STATUS_LABEL: Record<LiveStatus, string> = {
  operativa: "Operativa",
  degradada: "Degradada",
  caida: "Caída",
  sin_ingesta: "Sin ingesta",
  pendiente: "Pendiente",
};

/** Ícono textual: el color nunca es el único portador de información (§7.5). */
export const STATUS_ICON: Record<LiveStatus, string> = {
  operativa: "●",
  degradada: "▲",
  caida: "✕",
  sin_ingesta: "○",
  pendiente: "◌",
};

export interface SeriesPoint {
  valid_time: string;
  variable: string;
  value: number | null;
  unit: string;
  missing_reason: string | null;
  model: string;
  init_time: string;
  request_url: string;
}

/** Valor vigente: el último punto con hora de validez <= ahora (sin interpolar). */
export function currentPoint(points: SeriesPoint[], now: Date = new Date()): SeriesPoint | null {
  let best: SeriesPoint | null = null;
  for (const p of points) {
    if (new Date(p.valid_time) <= now && (!best || p.valid_time > best.valid_time)) best = p;
  }
  return best;
}

/**
 * Tendencia en `hours` horas: diferencia entre el valor vigente y el de exactamente `hours` antes
 * en la misma serie. Si falta cualquiera de los dos, no hay tendencia (null), nunca se estima.
 */
export function trend(points: SeriesPoint[], hours: number, now: Date = new Date()): number | null {
  const cur = currentPoint(points, now);
  if (!cur || cur.value === null) return null;
  const target = new Date(new Date(cur.valid_time).getTime() - hours * 3600_000).toISOString();
  const prev = points.find((p) => new Date(p.valid_time).toISOString() === target);
  if (!prev || prev.value === null) return null;
  return cur.value - prev.value;
}
