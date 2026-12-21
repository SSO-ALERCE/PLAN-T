// Presentación del ICF (categoría experimental de vigilancia, NO probabilidad). Funciones puras y testeables.

export interface Contribution {
  id: string; label: string; param: string; value: number; weight: number; f: number;
  points: number; points_lost: number; source: string;
}
export interface MissingIngredient { id: string; label: string; weight: number; reason: string }
export interface RegimeDetail {
  regime: "A" | "B" | "C"; name: string; status: "ok" | "datos_insuficientes" | "compuerta_cerrada";
  icf: number | null; gate_open: boolean | null; contributions: Contribution[]; missing: MissingIngredient[];
  reason: string | null;
}
export interface IndexRow {
  location_id: number; valid_time: string; model: string; init_time: string; run_id: number; model_version: string;
  status: "ok" | "datos_insuficientes"; icf: number | null; regime: "A" | "B" | "C" | null;
  level_label: string | null; level_color: string | null; confidence: "alta" | "media" | "baja";
  confidence_reasons: string[]; lead_hours: number; model_spread: number | null; regimes: RegimeDetail[];
  inputs: Record<string, number | null>; computed_at: string;
}

export const NO_DATA_COLOR = "#64748B";

/** Resultado vigente: el último con hora de validez <= ahora (sin interpolar entre pasos). */
export function currentIndex(rows: IndexRow[], now: Date = new Date()): IndexRow | null {
  let best: IndexRow | null = null;
  for (const r of rows) {
    if (new Date(r.valid_time) <= now && (!best || r.valid_time > best.valid_time)) best = r;
  }
  return best;
}

/** Máximo del ICF en las próximas `hours` horas (o null si ningún paso tiene ICF). */
export function peakAhead(rows: IndexRow[], hours: number, now: Date = new Date()): IndexRow | null {
  const end = now.getTime() + hours * 3600_000;
  let best: IndexRow | null = null;
  for (const r of rows) {
    const t = new Date(r.valid_time).getTime();
    if (t > now.getTime() && t <= end && r.icf !== null && (!best || r.icf > (best.icf ?? -1))) best = r;
  }
  return best;
}

export function dominantRegime(row: IndexRow): RegimeDetail | null {
  return row.regimes.find((g) => g.regime === row.regime) ?? null;
}

/** Los 3 ingredientes que más suman y los 3 que más puntos dejan sin sumar en el régimen dominante. */
export function topFactors(row: IndexRow): { up: Contribution[]; down: Contribution[] } {
  const g = dominantRegime(row);
  if (!g) return { up: [], down: [] };
  const up = [...g.contributions].filter((c) => c.points > 0).sort((a, b) => b.points - a.points).slice(0, 3);
  const down = [...g.contributions].filter((c) => c.points_lost > 0)
    .sort((a, b) => b.points_lost - a.points_lost).slice(0, 3);
  return { up, down };
}

const fmt = (v: number, d = 0) => v.toLocaleString("es-CL", { maximumFractionDigits: d, minimumFractionDigits: d });

/** Texto de análisis determinista: solo enumera lo que está en el resultado. Nunca habla de probabilidad. */
export function analysisText(row: IndexRow): string {
  if (row.status === "datos_insuficientes" || row.icf === null) {
    const reasons = row.regimes.filter((g) => g.reason).map((g) => `régimen ${g.regime}: ${g.reason}`);
    return `Datos insuficientes para calcular el índice (${reasons.join("; ") || "sin detalle"}).`;
  }
  const g = dominantRegime(row);
  const parts = [`Índice ${fmt(row.icf)} de 100 (${row.level_label?.toLowerCase()}), dominado por el régimen ${row.regime}` +
    (g ? ` (${g.name})` : "") + "."];
  if (g && g.status === "compuerta_cerrada") parts.push(`La condición mínima del régimen no se cumple: ${g.reason}.`);
  const { up, down } = topFactors(row);
  if (up.length) parts.push(`Suman: ${up.map((c) => `${c.label.toLowerCase()} (+${fmt(c.points, 1)})`).join(", ")}.`);
  if (down.length) parts.push(`Restan: ${down.map((c) => `${c.label.toLowerCase()} (−${fmt(c.points_lost, 1)})`).join(", ")}.`);
  if (g?.missing.length) parts.push(`Sin dato: ${g.missing.map((m) => m.label.toLowerCase()).join(", ")}.`);
  parts.push(`Confianza ${row.confidence}.`);
  return parts.join(" ");
}

export const REGIME_LABEL: Record<string, string> = { A: "A · Supercelular", B: "B · HSLC", C: "C · Trombas" };
