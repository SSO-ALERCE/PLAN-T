import Link from "next/link";
import { MapLoader } from "@/components/MapLoader";
import { MODELS, getLatestRuns, getLightning, getLocations, getSeries, parseModel } from "@/lib/data";
import { currentPoint, fmtBoth, fmtNumber } from "@/lib/format";

export const dynamic = "force-dynamic";

export default async function Home({ searchParams }: { searchParams: Promise<{ modelo?: string }> }) {
  const model = parseModel((await searchParams).modelo);
  const [locations, lightning, runs] = await Promise.all([getLocations(), getLightning(), getLatestRuns()]);
  const run = runs.find((r) => r.model === model);
  const byLoc = new Map(lightning.map((l) => [l.location_id, l]));
  const rows = await Promise.all(locations.map(async (loc) => {
    const series = await getSeries(loc.id, model, 6, ["cape", "temperature_2m", "wind_gusts_10m"]);
    const get = (v: string) => currentPoint(series.filter((p) => p.variable === v));
    return { loc, cape: get("cape"), t: get("temperature_2m"), gust: get("wind_gusts_10m") };
  }));

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
      <section aria-labelledby="mapa">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h1 id="mapa" className="text-base font-semibold">Mapa regional</h1>
          <form className="text-sm">
            <label>Modelo{" "}
              <select name="modelo" defaultValue={model} className="rounded border border-line bg-surface px-2 py-1">
                {MODELS.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
              </select>
            </label>{" "}
            <button className="rounded border border-line px-2 py-1">Aplicar</button>
          </form>
        </div>
        <MapLoader points={locations.map((l) => {
          const g = byLoc.get(l.id);
          return { slug: l.slug, name: l.name, commune: l.commune_name, lat: l.lat, lon: l.lon,
            flashes3h: g?.flashes_3h ?? null,
            glmComplete: g ? (g.files_read_3h ?? 0) >= (g.files_expected_3h ?? 0) : null };
        })} />
        <p className="mt-2 text-xs text-muted">
          Puntos: estaciones de la red EMA de la DMC (coordenadas oficiales del catálogo). Las comunas sin estación y los
          sectores acuáticos se agregarán cuando exista una fuente oficial de límites verificada. Corrida {model}:{" "}
          {run ? fmtBoth(run.init_time) : "Sin dato"}.
        </p>
      </section>

      <aside className="space-y-4">
        <section className="rounded border border-line bg-surface p-3" aria-labelledby="indice">
          <h2 id="indice" className="font-semibold">Índice de Condiciones Favorables</h2>
          <p className="mt-1 text-sm text-muted">
            El índice (ICF), su régimen y su confianza se publican en la Fase 2. Hasta entonces no se muestra ningún nivel.
          </p>
        </section>
        <section className="rounded border border-line bg-surface p-3" aria-labelledby="puntos">
          <h2 id="puntos" className="mb-2 font-semibold">Puntos de vigilancia · valor vigente (Pron.)</h2>
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted">
              <tr><th className="py-1">Punto</th><th className="text-right">T (°C)</th><th className="text-right">CAPE</th><th className="text-right">Ráfaga (m/s)</th><th className="text-right">Rayos 3 h</th></tr>
            </thead>
            <tbody>
              {rows.map(({ loc, cape, t, gust }) => (
                <tr key={loc.slug} className="border-t border-line">
                  <td className="py-1"><Link className="underline" href={`/ubicacion/${loc.slug}?modelo=${model}`}>{loc.name}</Link></td>
                  <td className="text-right">{fmtNumber(t?.value)}</td>
                  <td className="text-right">{fmtNumber(cape?.value, 0)}</td>
                  <td className="text-right">{fmtNumber(gust?.value)}</td>
                  <td className="text-right">{byLoc.get(loc.id)?.flashes_3h ?? "Sin dato"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-2 text-xs text-muted">
            Pronóstico {model} vía <a className="underline" href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>.
            Rayos: conteo derivado de NOAA GOES-19 GLM en un radio de 30 km. La ausencia de rayos no reduce ningún índice.
          </p>
        </section>
      </aside>
    </div>
  );
}
