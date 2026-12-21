import { NO_DATA_COLOR, REGIME_LABEL, topFactors, type IndexRow } from "@/lib/icf";

const NOT_PROBABILITY = "Categoría experimental de vigilancia, no una probabilidad.";

/** Nivel del ICF: el color acompaña al texto, nunca lo reemplaza (WCAG: el color no es el único medio). */
export function IcfBadge({ row, size = "sm" }: { row: IndexRow | null; size?: "sm" | "lg" }) {
  const color = row?.level_color ?? NO_DATA_COLOR;
  const big = size === "lg";
  return (
    <span className="inline-flex items-center gap-2" title={NOT_PROBABILITY}>
      <span aria-hidden className={`inline-block rounded-sm ${big ? "h-8 w-2" : "h-4 w-1.5"}`} style={{ background: color }} />
      {row && row.icf !== null ? (
        <span>
          <span className={big ? "text-3xl font-semibold" : "font-semibold"}>{Math.round(row.icf)}</span>
          <span className="text-muted">/100</span>{" "}
          <span className={big ? "block text-sm" : "text-xs"}>{row.level_label}</span>
        </span>
      ) : (
        <span className={big ? "text-lg font-semibold" : "text-sm"}>{row ? "Datos insuficientes" : "Sin dato"}</span>
      )}
    </span>
  );
}

export function IcfGauge({ row }: { row: IndexRow | null }) {
  const v = row?.icf ?? null;
  return (
    <div>
      <IcfBadge row={row} size="lg" />
      <div className="mt-2 h-2 w-full overflow-hidden rounded bg-ink" role="meter" aria-valuemin={0} aria-valuemax={100}
        aria-valuenow={v ?? undefined} aria-label="Índice de Condiciones Favorables">
        {v !== null && <div className="h-full" style={{ width: `${v}%`, background: row?.level_color ?? NO_DATA_COLOR }} />}
      </div>
      <div className="mt-0.5 flex justify-between text-[10px] text-muted"><span>0</span><span>20</span><span>40</span><span>60</span><span>80</span><span>100</span></div>
      <p className="mt-1 text-xs text-muted">{NOT_PROBABILITY}</p>
    </div>
  );
}

export function ContributionBars({ row }: { row: IndexRow }) {
  const g = row.regimes.find((r) => r.regime === row.regime);
  if (!g) return null;
  const { up, down } = topFactors(row);
  return (
    <div className="space-y-3 text-sm">
      <p className="text-xs text-muted">Régimen dominante: {REGIME_LABEL[g.regime]}. Puntos que aporta cada ingrediente (100 · peso · f).</p>
      <ul className="space-y-1.5">
        {g.contributions.map((c) => (
          <li key={c.id}>
            <div className="flex justify-between gap-2"><span>{c.label}</span>
              <span className="tabular-nums">{c.points.toFixed(1)} / {(100 * c.weight).toFixed(0)}</span></div>
            <div className="h-1.5 w-full rounded bg-ink" aria-hidden>
              <div className="h-full rounded bg-gray-300" style={{ width: `${(c.points / (100 * c.weight)) * 100}%` }} />
            </div>
            <p className="text-[11px] text-muted">valor {Number.isFinite(c.value) ? c.value.toFixed(2) : "Sin dato"} · {c.source}</p>
          </li>
        ))}
        {g.missing.map((m) => (
          <li key={m.id} className="text-muted">{m.label}: Sin dato ({m.reason}) · 0 / {(100 * m.weight).toFixed(0)}</li>
        ))}
      </ul>
      <div className="grid gap-2 sm:grid-cols-2">
        <div><h4 className="text-xs font-semibold">Suben el índice</h4>
          <ol className="list-decimal pl-5 text-xs">{up.length ? up.map((c) => <li key={c.id}>{c.label} (+{c.points.toFixed(1)})</li>) : <li>Ninguno</li>}</ol></div>
        <div><h4 className="text-xs font-semibold">Lo limitan</h4>
          <ol className="list-decimal pl-5 text-xs">{down.length ? down.map((c) => <li key={c.id}>{c.label} (−{c.points_lost.toFixed(1)})</li>) : <li>Ninguno</li>}</ol></div>
      </div>
    </div>
  );
}

export function RegimeTable({ row }: { row: IndexRow }) {
  const STATUS: Record<string, string> = { ok: "calculado", datos_insuficientes: "datos insuficientes", compuerta_cerrada: "condición mínima no cumplida" };
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-xs text-muted"><tr><th className="py-1">Régimen</th><th>Estado</th><th className="text-right">ICF</th></tr></thead>
      <tbody>
        {row.regimes.map((g) => (
          <tr key={g.regime} className="border-t border-line align-top">
            <td className="py-1">{REGIME_LABEL[g.regime]}</td>
            <td>{STATUS[g.status]}{g.reason ? <span className="block text-[11px] text-muted">{g.reason}</span> : null}</td>
            <td className="text-right">{g.icf === null ? "—" : Math.round(g.icf)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
