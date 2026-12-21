import Link from "next/link";
import { notFound } from "next/navigation";
import { SeriesChart, Sparkline } from "@/components/Charts";
import { ContributionBars, IcfGauge, RegimeTable } from "@/components/Icf";
import { Hodograph, SkewT } from "@/components/Sounding";
import { MODELS, getIndex, getLatestRuns, getProfileAt, getLightning, getLocations, getSeries, parseModel } from "@/lib/data";
import { analysisText, currentIndex, peakAhead } from "@/lib/icf";
import { buildLevels } from "@/lib/sounding";
import { currentPoint, fmtAge, fmtBoth, fmtNumber, trend, type SeriesPoint } from "@/lib/format";

export const dynamic = "force-dynamic";

const CARDS: { v: string; label: string; digits: number; trendH?: number; help: string }[] = [
  { v: "temperature_2m", label: "Temperatura", digits: 1, trendH: 3, help: "Temperatura del aire a 2 m." },
  { v: "relative_humidity_2m", label: "Humedad relativa", digits: 0, help: "Porcentaje de saturación del aire." },
  { v: "dew_point_2m", label: "Punto de rocío", digits: 1, help: "Cuanto más cerca de la temperatura, más húmedo el aire." },
  { v: "pressure_msl", label: "Presión (nivel del mar)", digits: 1, trendH: 3, help: "La tendencia es complementaria, nunca un indicador aislado." },
  { v: "cape", label: "CAPE", digits: 0, help: "Energía para el ascenso de una parcela. Los tornados chilenos suelen darse con CAPE bajo." },
  { v: "convective_inhibition", label: "CIN", digits: 0, help: "Energía que frena el inicio de la convección." },
  { v: "lifted_index", label: "Lifted Index", digits: 1, help: "Negativo indica inestabilidad." },
  { v: "wind_speed_10m", label: "Viento 10 m", digits: 1, help: "Velocidad media del viento a 10 m." },
  { v: "wind_gusts_10m", label: "Ráfagas 10 m", digits: 1, help: "Ráfaga máxima a 10 m." },
  { v: "boundary_layer_height", label: "Altura capa límite", digits: 0, help: "Espesor de la capa de mezcla." },
];
const PENDING = ["Régimen C (trombas): requiere SST y umbrales verificados",
  "Integración de observaciones al índice (hasta entonces la confianza máxima es media)"];
const DERIVED: { k: string; label: string; unit: string; d: number; help: string }[] = [
  { k: "mlcape", label: "MLCAPE", unit: "J/kg", d: 0, help: "Parcela mezclada 100 hPa." },
  { k: "mucape", label: "MUCAPE", unit: "J/kg", d: 0, help: "Parcela más inestable." },
  { k: "mllcl_m", label: "LCL (ML)", unit: "m", d: 0, help: "Base de nube estimada sobre el terreno del modelo." },
  { k: "srh0500", label: "SRH 0–500 m", unit: "m²/s²", d: 0, help: "Bunkers left-mover; negativo = ciclónico (HS)." },
  { k: "srh01", label: "SRH 0–1 km", unit: "m²/s²", d: 0, help: "Bunkers left-mover; negativo = ciclónico (HS)." },
  { k: "bwd01_ms", label: "Cizalladura 0–1 km", unit: "m/s", d: 1, help: "Diferencia vectorial del viento." },
  { k: "bwd06_ms", label: "Cizalladura 0–6 km", unit: "m/s", d: 1, help: "Diferencia vectorial del viento." },
  { k: "sherbe", label: "SHERBE", unit: "", d: 2, help: "Umbral ≥ 1 en Chile (Marín et al. 2024)." },
  { k: "stp_marin", label: "STP (Marín)", unit: "", d: 2, help: "Con signo; ≤ −0,3 favorable en Chile." },
  { k: "frontal_signal", label: "Señal frontal", unit: "", d: 2, help: "Hipótesis: fracción de 3 criterios en ±3 h." },
];

export default async function LocationPage({ params, searchParams }: {
  params: Promise<{ slug: string }>; searchParams: Promise<{ modelo?: string; horas?: string }>;
}) {
  const { slug } = await params;
  const sp = await searchParams;
  const model = parseModel(sp.modelo);
  const hours = [24, 48, 72].includes(Number(sp.horas)) ? Number(sp.horas) : 72;
  const loc = (await getLocations()).find((l) => l.slug === slug);
  if (!loc) notFound();
  const [series, runs, lightning, index] = await Promise.all([getSeries(loc.id, model, hours), getLatestRuns(), getLightning(),
    getIndex(model, { locationId: loc.id, pastH: hours, aheadH: hours })]);
  const icfNow = currentIndex(index);
  const icfPeak = peakAhead(index, 24);
  const snd = icfNow ? await getProfileAt(icfNow.run_id, loc.id, icfNow.valid_time) : null;
  const sndLevels = snd?.profile ? buildLevels(snd.profile, snd.surface) : null;
  const lmU = icfNow?.inputs.bunkers_left_u, lmV = icfNow?.inputs.bunkers_left_v;
  const storm: [number, number] | null = lmU != null && lmV != null ? [lmU, lmV] : null;
  const run = runs.find((r) => r.model === model);
  const glm = lightning.find((l) => l.location_id === loc.id);
  const now = Date.now();
  const by = (v: string) => series.filter((p) => p.variable === v).sort((a, b) => a.valid_time.localeCompare(b.valid_time));
  const chart = (pts: SeriesPoint[]) => pts.map((p) => ({ t: new Date(p.valid_time).getTime(), v: p.value }));

  return (
    <article className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="text-sm"><Link className="underline" href={`/?modelo=${model}`}>← Mapa</Link></p>
          <h1 className="text-xl font-semibold">{loc.name}</h1>
          <p className="text-sm text-muted">
            Comuna: {loc.commune_name ?? "sin asignar (faltan límites oficiales)"} · Estación DMC {loc.station_code}
            {loc.wmo_code ? ` (OMM ${loc.wmo_code})` : ""} · {loc.lat.toFixed(4)}, {loc.lon.toFixed(4)} ·{" "}
            <a className="underline" href={loc.source_url} target="_blank" rel="noopener noreferrer">fuente de coordenadas</a>
          </p>
        </div>
        <form className="flex gap-2 text-sm">
          <select name="modelo" defaultValue={model} aria-label="Modelo" className="rounded border border-line bg-surface px-2 py-1">
            {MODELS.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
          </select>
          <select name="horas" defaultValue={hours} aria-label="Ventana" className="rounded border border-line bg-surface px-2 py-1">
            {[24, 48, 72].map((h) => <option key={h} value={h}>±{h} h</option>)}
          </select>
          <button className="rounded border border-line px-2 py-1">Aplicar</button>
        </form>
      </div>

      <p className="text-sm text-muted">
        Corrida vigente {model}: {run ? `${fmtBoth(run.init_time)} (${fmtAge(run.init_time)})` : "Sin dato"} ·{" "}
        <a className="underline" href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>
      </p>

      <section aria-labelledby="icf" className="grid gap-4 rounded border border-line bg-surface p-3 lg:grid-cols-[320px_1fr]">
        <div className="space-y-3">
          <h2 id="icf" className="font-semibold">Índice de Condiciones Favorables</h2>
          <IcfGauge row={icfNow} />
          {icfNow ? (
            <>
              <p className="text-sm">{analysisText(icfNow)}</p>
              <p className="text-xs text-muted">
                Confianza <strong className="text-gray-100">{icfNow.confidence}</strong>
                {icfNow.confidence_reasons.length ? `: ${icfNow.confidence_reasons.join("; ")}` : ""}.
                {icfNow.model_spread !== null ? ` Dispersión entre modelos: ${Math.round(icfNow.model_spread)} puntos.` : ""}
              </p>
              <p className="text-[11px] text-muted">
                Válido {fmtBoth(icfNow.valid_time)} · plazo {Math.round(icfNow.lead_hours)} h · corrida {model}{" "}
                {new Date(icfNow.init_time).toISOString().slice(0, 13)}Z · {icfNow.model_version} · calculado {fmtBoth(icfNow.computed_at)}
              </p>
              <p className="text-xs">Máximo próximas 24 h: {icfPeak?.icf != null ? `${Math.round(icfPeak.icf)} (${fmtBoth(icfPeak.valid_time)})` : "Sin dato"}</p>
            </>
          ) : <p className="text-sm">Sin dato: el motor no ha publicado resultados para esta corrida.</p>}
        </div>
        {icfNow && (
          <div className="space-y-4">
            {icfNow.icf !== null && <ContributionBars row={icfNow} />}
            <RegimeTable row={icfNow} />
            <SeriesChart data={index.map((r) => ({ t: new Date(r.valid_time).getTime(), v: r.icf }))} now={now} unit="0–100" label="ICF" />
          </div>
        )}
      </section>

      {icfNow && (
        <section aria-labelledby="derivados" className="rounded border border-line bg-surface p-3">
          <h2 id="derivados" className="mb-2 font-semibold">Parámetros derivados (vigentes)</h2>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {DERIVED.map((d) => {
              const v = icfNow.inputs[d.k];
              return (
                <div key={d.k} className="rounded border border-line p-2">
                  <h3 className="text-xs">{d.label}</h3>
                  <p className="text-lg font-semibold">{fmtNumber(v, d.d)} <span className="text-xs font-normal text-muted">{v == null ? "" : d.unit}</span></p>
                  <p className="text-[11px] text-gray-300">{d.help}</p>
                </div>
              );
            })}
          </div>
          <p className="mt-2 text-[11px] text-muted">
            Calculados con MetPy desde el perfil del modelo (punto de grilla más cercano). Con menos de 3 niveles bajo 1 km,
            SRH 0–500 m y cizalladura 0–1 km tienen incertidumbre alta (ECMWF en Open-Meteo: solo 1000, 925 y 850 hPa bajo 700 hPa).
          </p>
        </section>
      )}

      <section aria-labelledby="sondeo" className="rounded border border-line bg-surface p-3">
        <h2 id="sondeo" className="mb-1 font-semibold">Perfil vertical del modelo</h2>
        {icfNow && sndLevels && sndLevels.levels.length >= 2 ? (
          <>
            <p className="mb-3 text-[11px] text-muted">
              Pronóstico {model}, corrida {new Date(icfNow.init_time).toISOString().slice(0, 13)}Z, válido {fmtBoth(icfNow.valid_time)} ·
              {" "}{sndLevels.levels.length} niveles{sndLevels.dropped ? ` (${sndLevels.dropped} descartados por valores nulos)` : ""}
              {snd?.surface.surface_pressure == null ? " · sin presión en superficie: el perfil no incluye el nivel de superficie" : ""} ·
              {" "}<a className="underline" href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">Weather data by Open-Meteo.com</a>.
              No es un radiosondeo observado.
            </p>
            <div className="grid gap-4 lg:grid-cols-2">
              <SkewT levels={sndLevels.levels} />
              <Hodograph levels={sndLevels.levels} storm={storm} />
            </div>
          </>
        ) : <p className="text-sm">Sin dato: no hay perfil para la hora del índice vigente.</p>}
      </section>

      <section aria-labelledby="tarjetas">
        <h2 id="tarjetas" className="sr-only">Variables</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {CARDS.map((c) => {
            const pts = by(c.v);
            const cur = currentPoint(pts);
            const tr = c.trendH ? trend(pts, c.trendH) : null;
            const unit = cur?.unit ?? pts[0]?.unit ?? "";
            return (
              <div key={c.v} className="rounded border border-line bg-surface p-3">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm">{c.label}</h3>
                  <span className="rounded border border-line px-1 text-[10px] uppercase tracking-wide text-muted" title="Pronóstico de modelo">Pron.</span>
                </div>
                {cur && cur.value !== null ? (
                  <p className="text-2xl font-semibold">{fmtNumber(cur.value, c.digits)} <span className="text-sm font-normal text-muted">{unit}</span></p>
                ) : (
                  <p className="text-base font-semibold">Sin dato
                    <span className="block text-xs font-normal text-muted">{cur?.missing_reason ?? pts.find((p) => p.missing_reason)?.missing_reason ?? "sin valores en la ventana"}</span>
                  </p>
                )}
                {tr !== null && <p className="text-xs text-muted">{tr > 0 ? "▲" : tr < 0 ? "▼" : "="} {fmtNumber(tr, 1)} {unit} en {c.trendH} h</p>}
                <Sparkline data={chart(pts)} now={now} />
                <p className="mt-1 text-[11px] text-muted">
                  Válido {cur ? fmtBoth(cur.valid_time) : "Sin dato"}<br />
                  {cur && <a className="underline" href={cur.request_url} target="_blank" rel="noopener noreferrer">Open-Meteo · {cur.model} · corrida {new Date(cur.init_time).toISOString().slice(0, 13)}Z</a>}
                </p>
                <p className="mt-1 text-xs text-gray-300">{c.help}</p>
              </div>
            );
          })}
          <div className="rounded border border-line bg-surface p-3">
            <div className="flex items-start justify-between gap-2">
              <h3 className="text-sm">Rayos GLM (30 km)</h3>
              <span className="rounded border border-line px-1 text-[10px] uppercase tracking-wide text-muted">Obs.</span>
            </div>
            <p className="text-2xl font-semibold">{glm?.flashes_3h ?? "Sin dato"}</p>
            <p className="text-xs text-muted">
              Flashes en 3 h · {glm ? `${glm.files_read_3h}/${glm.files_expected_3h} archivos leídos · ventana hasta ${fmtBoth(glm.last_window_end)}` : "sin ingesta reciente"}
            </p>
            <p className="mt-1 text-xs text-gray-300">Conteo derivado de NOAA GOES-19 GLM. La ausencia de rayos no reduce el índice.</p>
          </div>
        </div>
      </section>

      <section aria-labelledby="series" className="rounded border border-line bg-surface p-3">
        <h2 id="series" className="mb-2 font-semibold">Series ±{hours} h</h2>
        <p className="mb-3 text-xs text-muted">
          Cada hora usa la corrida más reciente que la cubre; antes de &quot;ahora&quot; son pronósticos de corridas anteriores,
          no observaciones. Zona sombreada = pronóstico futuro. Solo pasos nativos del modelo (sin interpolar).
        </p>
        <div className="grid gap-4 lg:grid-cols-2">
          {["temperature_2m", "pressure_msl", "cape", "wind_gusts_10m"].map((v) => {
            const pts = by(v);
            const card = CARDS.find((c) => c.v === v)!;
            return pts.length ? <SeriesChart key={v} data={chart(pts)} now={now} unit={pts[0].unit} label={card.label} />
              : <p key={v} className="text-sm">{card.label}: Sin dato</p>;
          })}
        </div>
      </section>

      <section className="rounded border border-line bg-surface p-3 text-sm text-muted">
        <h2 className="mb-1 font-semibold text-gray-100">Pendiente</h2>
        <ul className="list-disc pl-5">{PENDING.map((p) => <li key={p}>{p}</li>)}</ul>
      </section>
    </article>
  );
}
