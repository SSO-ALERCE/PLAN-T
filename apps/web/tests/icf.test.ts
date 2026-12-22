import { describe, expect, it } from "vitest";
import { analysisText, currentIndex, peakAhead, topFactors, type IndexRow } from "@/lib/icf";

// Estructura igual a la que escribe engine/sevt_engine/job.py; los números replican la salida del motor para
// el caso Puerto Varas 2025-05-25 19 UTC (engine/tests/test_job.py), no son datos de producción.
const contrib = (id: string, label: string, weight: number, f: number) => ({
  id, label, param: id, value: 0, weight, f, points: 100 * weight * f, points_lost: 100 * weight * (1 - f), source: "test" });
const row = (valid_time: string, icf: number | null): IndexRow => ({
  location_id: 1, valid_time, model: "gfs_global", init_time: "2025-05-25T00:00:00Z", run_id: 1, model_version: "icf-v1",
  status: icf === null ? "datos_insuficientes" : "ok", icf, regime: icf === null ? null : "B",
  level_label: icf === null ? null : "Condiciones altamente favorables", level_color: "#C2410C",
  confidence: "media", confidence_reasons: [], lead_hours: 19, model_spread: null, inputs: {}, computed_at: valid_time,
  regimes: [{ regime: "B", name: "HSLC frontal/posfrontal", status: icf === null ? "datos_insuficientes" : "ok", icf,
    gate_open: icf !== null, missing: [], reason: icf === null ? "falta: Forzamiento frontal" : null,
    contributions: [contrib("srh0500", "Helicidad ciclónica 0–500 m", 0.35, 1), contrib("sherbe", "SHERBE", 0.25, 1),
      contrib("forcing", "Forzamiento frontal", 0.25, 0), contrib("lcl", "LCL bajo", 0.15, 1)] }],
});

describe("icf", () => {
  const rows = [row("2025-05-25T18:00:00Z", 75), row("2025-05-25T19:00:00Z", 75), row("2025-05-25T23:00:00Z", null)];
  it("vigente = último paso con validez <= ahora", () => {
    expect(currentIndex(rows, new Date("2025-05-25T19:30:00Z"))?.valid_time).toBe("2025-05-25T19:00:00Z");
    expect(currentIndex(rows, new Date("2025-05-25T10:00:00Z"))).toBeNull();
  });
  it("pico futuro ignora pasos sin ICF", () => {
    expect(peakAhead(rows, 6, new Date("2025-05-25T18:30:00Z"))?.icf).toBe(75);
    expect(peakAhead(rows, 6, new Date("2025-05-25T20:00:00Z"))).toBeNull();
  });
  it("factores que suman y restan", () => {
    const { up, down } = topFactors(rows[1]);
    expect(up.map((c) => c.id)).toEqual(["srh0500", "sherbe", "lcl"]);
    expect(down.map((c) => c.id)).toEqual(["forcing"]);
  });
  it("texto sin probabilidades y con datos insuficientes explícitos", () => {
    const t = analysisText(rows[1]);
    expect(t).toContain("Índice 75 de 100");
    expect(t).not.toMatch(/probabilidad|%|inminente/i);
    expect(analysisText(rows[2])).toContain("Datos insuficientes");
  });
});
