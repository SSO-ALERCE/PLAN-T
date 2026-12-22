import "server-only";
import { PostgrestClient } from "@supabase/postgrest-js";
import type { LiveStatus, SeriesPoint } from "./format";
import type { IndexRow } from "./icf";
import type { ProfileRow, SurfaceAtTime } from "./sounding";

// Solo la anon key: lectura pública controlada por RLS (CLAUDE.md §1.3).
function db() {
  const base = process.env.NEXT_PUBLIC_SUPABASE_URL;
  const key = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
  if (!base || !key) throw new Error("Faltan NEXT_PUBLIC_SUPABASE_URL / NEXT_PUBLIC_SUPABASE_ANON_KEY");
  const rest = process.env.NEXT_PUBLIC_SUPABASE_REST_URL || `${base.replace(/\/$/, "")}/rest/v1`;
  return new PostgrestClient(rest, {
    schema: "sevt",
    headers: { apikey: key, Authorization: `Bearer ${key}` },
    fetch: (input, init) => fetch(input, { ...init, next: { revalidate: 120 } }),
  });
}

export interface SourceStatus {
  source_id: string; name: string; organization: string; doc_url: string; license: string | null;
  attribution: string | null; registry_status: string; verified_at: string; status: LiveStatus | null;
  last_success_at: string | null; last_attempt_at: string | null; last_error: string | null;
  latest_data_time: string | null; actual_latency: string | null; expected_latency: string; computed_at: string | null;
}

export interface Location {
  id: number; slug: string; name: string; kind: string; commune_slug: string | null; commune_name: string | null;
  station_code: string | null; wmo_code: string | null; lat: number; lon: number; elevation_m: number | null;
  source_url: string;
}

export interface Lightning {
  location_id: number; flashes_1h: number | null; flashes_3h: number | null; files_read_3h: number | null;
  files_expected_3h: number | null; last_window_end: string | null; radius_km: number | null; source_url: string | null;
}

export interface ModelRun { model: string; init_time: string; available_time: string | null; fetched_at: string;
  request_url: string; native_step_seconds: number; meta_url: string }

export const MODELS = [
  { id: "gfs_global", label: "GFS 0,25° (NOAA)" },
  { id: "ecmwf_ifs025", label: "ECMWF IFS 0,25°" },
  { id: "icon_global", label: "ICON global (DWD)" },
] as const;
export type ModelId = (typeof MODELS)[number]["id"];

export function parseModel(v: string | string[] | undefined): ModelId {
  return MODELS.some((m) => m.id === v) ? (v as ModelId) : "gfs_global";
}

async function ok<T>(p: PromiseLike<{ data: T | null; error: { message: string } | null }>): Promise<T> {
  const { data, error } = await p;
  if (error) throw new Error(error.message);
  return data as T;
}

export const getSources = () =>
  ok<SourceStatus[]>(db().from("source_status_v").select("*").order("source_id"));

export const getLocations = () =>
  ok<Location[]>(db().from("locations_v").select("*").eq("active", true).order("lat", { ascending: false }));

export const getLightning = () => ok<Lightning[]>(db().from("lightning_recent_v").select("*"));

export const getLatestRuns = () =>
  ok<ModelRun[]>(db().from("latest_model_runs").select("model,init_time,available_time,fetched_at,request_url,native_step_seconds,meta_url")
    .eq("source_id", "open_meteo_forecast"));

export async function getSeries(locationId: number, model: ModelId, hours = 72, variables?: string[]) {
  const now = Date.now();
  return ok<SeriesPoint[]>(db().rpc("location_series", {
    p_location_id: locationId, p_model: model,
    p_from: new Date(now - hours * 3600_000).toISOString(), p_to: new Date(now + hours * 3600_000).toISOString(),
    p_variables: variables ?? null,
  }));
}

// ICF (Fase 2): resultados por punto, modelo y hora de validez desde la corrida más reciente que la cubre.
export async function getIndex(model: ModelId, opts: { locationId?: number; pastH?: number; aheadH?: number } = {}) {
  const now = Date.now();
  let q = db().from("index_latest_v").select("*").eq("model", model)
    .gte("valid_time", new Date(now - (opts.pastH ?? 6) * 3600_000).toISOString())
    .lte("valid_time", new Date(now + (opts.aheadH ?? 72) * 3600_000).toISOString())
    .order("valid_time");
  if (opts.locationId !== undefined) q = q.eq("location_id", opts.locationId);
  return ok<IndexRow[]>(q);
}

// Perfil de la misma corrida y hora que el ICF mostrado (coherencia entre índice y gráficos).
export async function getProfileAt(runId: number, locationId: number, validTime: string) {
  const [prof, sfc] = await Promise.all([
    ok<ProfileRow[]>(db().from("model_profiles").select("*").eq("run_id", runId).eq("location_id", locationId)
      .eq("valid_time", validTime).limit(1)),
    ok<{ variable: string; value: number | null }[]>(db().from("model_values").select("variable,value")
      .eq("run_id", runId).eq("location_id", locationId).eq("valid_time", validTime).eq("level_hpa", 0)
      .in("variable", ["surface_pressure", "temperature_2m", "dew_point_2m", "wind_speed_10m", "wind_direction_10m"])),
  ]);
  const get = (v: string) => sfc.find((r) => r.variable === v)?.value ?? null;
  const surface: SurfaceAtTime = { surface_pressure: get("surface_pressure"), temperature_2m: get("temperature_2m"),
    dew_point_2m: get("dew_point_2m"), wind_speed_10m: get("wind_speed_10m"), wind_direction_10m: get("wind_direction_10m") };
  return { profile: prof[0] ?? null, surface };
}
