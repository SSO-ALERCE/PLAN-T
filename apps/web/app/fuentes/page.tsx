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
        <h2 id="metodologia" className="mb-1 font-semibold">Metodología (icf-v1)</h2>
        <div className="space-y-2 text-muted">
          <p>
            El ICF es una <strong className="text-gray-100">categoría experimental de vigilancia de 0 a 100, no una probabilidad</strong>.
            La versión icf-v1 es una hipótesis inicial sin calibrar ni validar.
          </p>
          <ul className="list-disc pl-5">
            <li>Parámetros calculados con MetPy desde los perfiles de GFS, ECMWF e ICON (Open-Meteo), solo en pasos nativos del modelo.</li>
            <li>Hemisferio sur: helicidad ciclónica negativa, movimiento de tormenta Bunkers left-mover. El índice usa −SRH (la anticiclónica no suma) y el STP conserva el signo.</li>
            <li>Régimen B (bajo CAPE y alta cizalladura, el entorno documentado de los tornados chilenos): SRH 0–500 m normalizada a 75 m²/s² y SHERBE ≥ 1, de Marín et al. (2024).</li>
            <li>Régimen A (supercelular): normalizaciones del SPC de EE. UU., declaradas como tales y pendientes de calibración local.</li>
            <li>Régimen C (trombas): sin umbrales verificados todavía; no puntúa.</li>
            <li>Si falta un ingrediente con peso ≥ 0,20, el resultado es &quot;Datos insuficientes&quot;; no se renormaliza.</li>
            <li>Confianza alta, media o baja según plazo, datos faltantes, resolución vertical, dispersión entre modelos y estado de la fuente. Sin observaciones integradas, la máxima es media.</li>
            <li>La ausencia de rayos nunca reduce el índice.</li>
          </ul>
          <p>
            Fórmulas, fuentes de cada umbral, caso de estudio y limitaciones:{" "}
            <a className="underline" href="https://github.com/SSO-ALERCE/PLAN-T/blob/main/docs/METHODOLOGY.md" target="_blank" rel="noopener noreferrer">docs/METHODOLOGY.md</a>.
            Referencia principal: Marín et al. (2024),{" "}
            <a className="underline" href="https://doi.org/10.1175/MWR-D-23-0249.1" target="_blank" rel="noopener noreferrer">doi:10.1175/MWR-D-23-0249.1</a>.
          </p>
        </div>
      </section>
    </article>
  );
}
