import Link from "next/link";
import { getSources } from "@/lib/data";
import { fmtBoth, type LiveStatus } from "@/lib/format";
import { StatusChip } from "./StatusChip";

const SHORT: Record<string, string> = {
  open_meteo_forecast: "Modelos", goes19_glm: "Rayos GLM", uwyo_sounding: "Radiosondeo",
  dmc_ema_data: "Estaciones DMC",
};

export async function Header() {
  let chips: { id: string; name: string; status: LiveStatus; latest: string | null }[] = [];
  let lastUpdate: string | null = null;
  let error: string | null = null;
  try {
    const sources = await getSources();
    chips = sources
      .filter((s) => s.source_id in SHORT)
      .map((s) => ({
        id: s.source_id, name: SHORT[s.source_id],
        status: (s.registry_status === "pendiente" ? "pendiente" : (s.status ?? "sin_ingesta")) as LiveStatus,
        latest: s.latest_data_time,
      }));
    lastUpdate = sources.map((s) => s.last_success_at).filter(Boolean).sort().at(-1) ?? null;
  } catch (e) {
    error = (e as Error).message;
  }
  return (
    <header className="border-b border-line bg-ink px-4 py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link href="/" className="text-lg font-semibold text-gray-50">
            Vigilancia experimental de tornados y trombas marinas
          </Link>
          <p className="text-sm text-muted">Región de Los Lagos · Última ingesta: {fmtBoth(lastUpdate)}</p>
        </div>
        <nav aria-label="Secciones" className="flex gap-4 text-sm">
          <Link className="underline" href="/">Mapa</Link>
          <Link className="underline" href="/fuentes">Fuentes y metodología</Link>
          <a className="underline" href="https://www.senapred.cl/alertas/" target="_blank" rel="noopener noreferrer">SENAPRED</a>
          <a className="underline" href="https://www.meteochile.gob.cl" target="_blank" rel="noopener noreferrer">DMC</a>
        </nav>
      </div>
      <div className="mt-2 flex flex-wrap gap-2" aria-label="Estado de las fuentes">
        {error ? (
          <span className="rounded border border-bad px-2 py-0.5 text-xs text-red-300">✕ Base de datos no disponible: {error}</span>
        ) : (
          chips.map((c) => <StatusChip key={c.id} name={c.name} status={c.status} latest={c.latest} />)
        )}
      </div>
    </header>
  );
}
