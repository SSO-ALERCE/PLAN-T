import { describe, expect, it } from "vitest";
import { currentPoint, fmtAge, fmtNumber, intervalHours, trend, type SeriesPoint } from "@/lib/format";

const base = { variable: "pressure_msl", unit: "hPa", missing_reason: null, model: "gfs_global",
  init_time: "2026-12-21T06:00:00Z", request_url: "https://api.open-meteo.com/v1/forecast" };
const pts: SeriesPoint[] = [
  { ...base, valid_time: "2026-12-21T09:00:00Z", value: 1012.0 },
  { ...base, valid_time: "2026-12-21T12:00:00Z", value: 1009.5 },
  { ...base, valid_time: "2026-12-21T15:00:00Z", value: 1008.0 },
];

describe("format", () => {
  it("muestra 'Sin dato' en vez de inventar", () => {
    expect(fmtNumber(null)).toBe("Sin dato");
    expect(fmtAge(null)).toBe("Sin dato");
  });
  it("valor vigente = último con validez <= ahora, sin interpolar", () => {
    expect(currentPoint(pts, new Date("2026-12-21T13:30:00Z"))?.value).toBe(1009.5);
    expect(currentPoint(pts, new Date("2026-12-21T08:00:00Z"))).toBeNull();
  });
  it("tendencia exige ambos extremos", () => {
    expect(trend(pts, 3, new Date("2026-12-21T13:00:00Z"))).toBeCloseTo(-2.5);
    expect(trend(pts, 6, new Date("2026-12-21T13:00:00Z"))).toBeNull();
    const withNull = [{ ...pts[0], value: null, missing_reason: "x" }, pts[1]];
    expect(trend(withNull, 3, new Date("2026-12-21T13:00:00Z"))).toBeNull();
  });
  it("interpreta intervalos de PostgreSQL", () => {
    expect(intervalHours("07:42:06.78")).toBeCloseTo(7.7, 1);
    expect(intervalHours("1 day 02:00:00")).toBe(26);
    expect(intervalHours(null)).toBeNull();
  });
});
