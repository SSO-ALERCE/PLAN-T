import { getSources } from "@/lib/data";
import { STATUS_ICON, STATUS_LABEL, fmtAge, fmtBoth, intervalHours, type LiveStatus } from "@/lib/format";

export const dynamic = "force-dynamic";

const REGISTRY: Record<string, string> = {
  operativa: "Operativa", degradada: "Degradada", caida: "Caída", descartada: "Descartada",
  pendiente: "Pendiente de verificación", solo_enlace: "Solo enlace (sin API pública)",
};

export default async function SourcesPage() {
  const sources = await getSources();
  return (
    <article className="space-y-4">
      <h1 className="text-xl font-semibold">Fuentes y estado</h1>
      <p className="text-sm text-muted">
        Registro completo con evidencia en <code>docs/SOURCES.md</code>. Estado en vivo: operativa si la latencia real es como
        máximo el doble de la esperada; degradada si la supera; caída ante error o sin datos.
      </p>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[800px] text-sm">
          <caption className="sr-only">Fuentes de datos</caption>
          <thead className="text-left text-xs text-muted">
            <tr><th className="py-1">Fuente</th><th>Registro</th><th>Estado en vivo</th><th>Último dato</th><th>Latencia real / esperada</th><th>Licencia</th></tr>
          </thead>
          <tbody>
            {sources.map((s) => {
              const st = s.status as LiveStatus | null;
              const real = intervalHours(s.actual_latency);
              const exp = intervalHours(s.expected_latency);
              return (
                <tr key={s.source_id} className="border-t border-line align-top">
                  <td className="py-2"><a className="underline" href={s.doc_url} target="_blank" rel="noopener noreferrer">{s.name}</a>
                    <div className="text-xs text-muted">{s.organization} · verificada {s.verified_at}</div></td>
                  <td>{REGISTRY[s.registry_status] ?? s.registry_status}</td>
                  <td>{st ? `${STATUS_ICON[st]} ${STATUS_LABEL[st]}` : "—"}
                    {s.last_error && <div className="text-xs text-red-300">{s.last_error}</div>}</td>
                  <td>{s.latest_data_time ? <>{fmtBoth(s.latest_data_time)}<div className="text-xs text-muted">{fmtAge(s.latest_data_time)}</div></> : "Sin dato"}</td>
                  <td>{real !== null ? `${real.toFixed(1)} h` : "—"} / {exp !== null ? `${exp.toFixed(1)} h` : "—"}</td>
                  <td className="max-w-xs text-xs">{s.license ?? "No verificada"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <section className="rounded border border-line bg-surface p-3 text-sm">
        <h2 className="mb-1 font-semibold">Metodología</h2>
        <p className="text-muted">
          El Índice de Condiciones Favorables (ICF) se incorpora en la Fase 2 con su documentación en <code>docs/METHODOLOGY.md</code>.
          Convención del hemisferio sur: la helicidad ciclónica es negativa y se usa el movimiento de tormenta Bunkers left-mover.
        </p>
      </section>
    </article>
  );
}
