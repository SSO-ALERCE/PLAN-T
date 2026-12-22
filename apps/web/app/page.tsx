import Link from "next/link";
import { MapLoader } from "@/components/MapLoader";
import { IcfBadge } from "@/components/Icf";
import { MODELS, getIndex, getLatestRuns, getLightning, getLocations, getSeries, parseModel } from "@/lib/data";
import { NO_DATA_COLOR, REGIME_LABEL, currentIndex, peakAhead } from "@/lib/icf";
import { currentPoint, fmtBoth, fmtNumber } from "@/lib/format";

export const dynamic = "force-dynamic";

export default async function Home({ searchParams }: { searchParams: Promise<{ modelo?: string }> }) {
  const model = parseModel((await searchParams).modelo);
  const [locations, lightning, runs, index] = await Promise.all([getLocations(), getLightning(), getLatestRuns(),
    getIndex(model, { pastH: 6, aheadH: 24 })]);
  const run = runs.find((r) => r.model === model);
  const byLoc = new Map(lightning.map((l) => [l.location_id, l]));
  const icfByLoc = new Map(locations.map((l) => {
    const rows = index.filter((r) => r.location_id === l.id);
    return [l.id, { now: currentIndex(rows), peak: peakAhead(rows, 24) }];
  }));
  const ranking = [...locations].sort((a, b) =>
    (icfByLoc.get(b.id)?.now?.icf ?? -1) - (icfByLoc.get(a.id)?.now?.icf ?? -1));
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
          const cur = icfByLoc.get(l.id)?.now ?? null;
          return { icf: cur?.icf ?? null, color: cur?.level_color ?? NO_DATA_COLOR,
            icfLabel: cur ? (cur.level_label ?? "Datos insuficientes") : "Sin dato", slug: l.slug, name: l.name, commune: l.commune_name, lat: l.lat, lon: l.lon,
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
          <h2 id="indice" className="font-semibold">Índice de Condiciones Favorables (ICF) · {model}</h2>
          <p className="mb-2 mt-1 text-xs text-muted">
            Categoría experimental de vigilancia (0–100), no una probabilidad. Versión icf-v1 sin calibrar.{" "}
            <Link className="underline" href="/fuentes">Fuentes y metodología</Link>
          </p>
          <table className="w-full text-sm">
            <thead className="text-left text-xs text-muted">
              <tr><th className="py-1">Punto</th><th>Vigente</th><th>Confianza</th><th className="text-right">Máx. 24 h</th></tr>
            </thead>
            <tbody>
              {ranking.map((loc) => {
                const x = icfByLoc.get(loc.id);
                return (
                  <tr key={loc.slug} className="border-t border-line align-top">
                    <td className="py-1"><Link className="underline" href={`/ubicacion/${loc.slug}?modelo=${model}`}>{loc.name}</Link>
                      {x?.now?.regime && <span className="block text-[11px] text-muted">{REGIME_LABEL[x.now.regime]}</span>}</td>
                    <td><IcfBadge row={x?.now ?? null} /></td>
                    <td className="text-xs">{x?.now?.confidence ?? "Sin dato"}</td>
                    <td className="text-right">{x?.peak?.icf != null ? Math.round(x.peak.icf) : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="mt-2 text-[11px] text-muted">
            Cálculo propio (MetPy) sobre la corrida {model} {run ? fmtBoth(run.init_time) : "Sin dato"} ·{" "}
            <a className="underline" href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>.
            Vigilancia ante amenazas: consultar siempre DMC y SENAPRED.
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
