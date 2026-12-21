import { describe, expect, it } from "vitest";
import { buildLevels, dewpoint, windUV, type ProfileRow } from "@/lib/sounding";

describe("sounding", () => {
  it("Td con HR 100 % igual a T y menor con HR baja", () => {
    expect(dewpoint(10, 100)).toBeCloseTo(10, 5);
    // Referencia medida el 2026-12-21 con MetPy 1.7.1 dewpoint_from_relative_humidity:
    // (10 °C, 50 %) → 0,0479 °C; (−20 °C, 30 %) → −33,175 °C. Tolerancia ±0,05 °C (solo visualización).
    expect(Math.abs(dewpoint(10, 50) - 0.0479)).toBeLessThan(0.05);
    expect(Math.abs(dewpoint(-20, 30) - -33.175)).toBeLessThan(0.05);
  });
  it("viento del oeste (270°) sopla hacia el este: u > 0", () => {
    const [u, v] = windUV(10, 270);
    expect(u).toBeCloseTo(10, 5);
    expect(v).toBeCloseTo(0, 5);
  });
  it("descarta niveles bajo el terreno y con nulos, sin rellenar", () => {
    const prof: ProfileRow = { run_id: 1, location_id: 1, valid_time: "2026-12-21T12:00:00Z", levels_hpa: [1000, 975, 950, 925],
      temperature_c: [12, 11, null, 9], relative_humidity: [80, 80, 80, 80], wind_speed_ms: [5, 6, 7, 8],
      wind_direction_deg: [300, 300, 300, 300], geopotential_height_m: [100, 300, 500, 750] };
    const { levels, dropped } = buildLevels(prof, { surface_pressure: 990, temperature_2m: 13, dew_point_2m: 10,
      wind_speed_10m: 4, wind_direction_10m: 290 });
    expect(levels.map((l) => l.p)).toEqual([990, 975, 925]);
    expect(dropped).toBe(1);
  });
});
