import { SKEW, skewXY, type Level } from "@/lib/sounding";

const W = 420, H = 460;
const LABELS = new Set([1000, 850, 700, 500, 300, 200]);
const ISOBARS = [1000, 925, 850, 700, 500, 400, 300, 250, 200, 150, 100];

/** Skew-T log-p con T (línea clara) y Td (línea discontinua) en los niveles entregados por el modelo. */
export function SkewT({ levels }: { levels: Level[] }) {
  const line = (key: "t" | "td") => levels.map((l) => skewXY(l[key], l.p, W, H).join(",")).join(" ");
  const isotherms = [];
  for (let t = -100; t <= 50; t += 10) {
    const [x1, y1] = skewXY(t, SKEW.pBottom, W, H);
    const [x2, y2] = skewXY(t, SKEW.pTop, W, H);
    isotherms.push(<line key={t} x1={x1} y1={y1} x2={x2} y2={y2} stroke={t === 0 ? "#6b7280" : "#374151"} strokeWidth={t === 0 ? 1 : 0.6} />);
  }
  return (
    <figure>
      <figcaption className="mb-1 text-sm">Skew-T log-p</figcaption>
      <svg viewBox={`-34 -14 ${W + 40} ${H + 32}`} className="w-full max-w-[460px]" role="img"
        aria-label={`Perfil de temperatura y punto de rocío con ${levels.length} niveles`}>
        <defs><clipPath id="sk"><rect x={0} y={0} width={W} height={H} /></clipPath></defs>
        <rect x={0} y={0} width={W} height={H} fill="#111827" stroke="#374151" />
        <g clipPath="url(#sk)">
          {isotherms}
          {ISOBARS.map((p) => { const y = skewXY(0, p, W, H)[1]; return <line key={p} x1={0} x2={W} y1={y} y2={y} stroke="#374151" strokeWidth={0.6} />; })}
          <polyline points={line("t")} fill="none" stroke="#f3f4f6" strokeWidth={2} />
          <polyline points={line("td")} fill="none" stroke="#9ca3af" strokeWidth={2} strokeDasharray="5 3" />
          {levels.map((l) => { const [x, y] = skewXY(l.t, l.p, W, H); return <circle key={l.p} cx={x} cy={y} r={1.8} fill="#f3f4f6" />; })}
        </g>
        {ISOBARS.map((p) => { const y = skewXY(0, p, W, H)[1]; return <text key={p} x={-4} y={y + 3} fontSize={9} fill="#9ca3af" textAnchor="end">{p}</text>; })}
        {[-80, -70, -60, -50, -40, -30, -20, -10].map((t) => { const [x] = skewXY(t, SKEW.pTop, W, H);
          return x >= 0 && x <= W ? <text key={`top${t}`} x={x} y={-3} fontSize={9} fill="#9ca3af" textAnchor="middle">{t}°</text> : null; })}
        {[-30, -20, -10, 0, 10, 20, 30, 40].map((t) => { const x = ((t - SKEW.tMin) / (SKEW.tMax - SKEW.tMin)) * W;
          return <text key={t} x={x} y={H + 12} fontSize={9} fill="#9ca3af" textAnchor="middle">{t}</text>; })}
      </svg>
      <p className="text-[11px] text-muted">Eje vertical: presión (hPa). Temperatura en °C a lo largo de las isotermas inclinadas 45° (etiquetas abajo y arriba). Línea continua: temperatura; discontinua: punto de rocío (desde HR). Puntos: niveles del modelo, sin interpolar.</p>
    </figure>
  );
}

/** Hodógrafo (u, v) desde la superficie hacia arriba, con el movimiento Bunkers left-mover del motor. */
export function Hodograph({ levels, storm }: { levels: Level[]; storm: [number, number] | null }) {
  const pts = levels.filter((l) => l.p >= 200);
  const maxV = Math.max(20, ...pts.map((l) => Math.hypot(l.u, l.v)), storm ? Math.hypot(...storm) : 0);
  const R = Math.ceil(maxV / 10) * 10, S = 180, k = S / R;
  const xy = (u: number, v: number) => [u * k, -v * k] as const;
  const rings = Array.from({ length: R / 10 }, (_, i) => (i + 1) * 10);
  const band = (p: number) => (p >= 850 ? "#f3f4f6" : p >= 500 ? "#9ca3af" : "#6b7280");
  return (
    <figure>
      <figcaption className="mb-1 text-sm">Hodógrafo (superficie → 200 hPa)</figcaption>
      <svg viewBox={`${-S - 14} ${-S - 10} ${2 * S + 28} ${2 * S + 20}`} className="w-full max-w-[380px]" role="img"
        aria-label="Hodógrafo del viento por nivel">
        <rect x={-S - 10} y={-S - 10} width={2 * S + 20} height={2 * S + 20} fill="#111827" />
        {rings.map((r) => <circle key={r} r={r * k} fill="none" stroke="#374151" strokeWidth={0.7} />)}
        {rings.map((r) => <text key={`t${r}`} x={r * k + 2} y={-2} fontSize={9} fill="#9ca3af">{r}</text>)}
        <line x1={-S} x2={S} y1={0} y2={0} stroke="#374151" /><line y1={-S} y2={S} x1={0} x2={0} stroke="#374151" />
        {pts.slice(1).map((l, i) => { const a = xy(pts[i].u, pts[i].v), b = xy(l.u, l.v);
          return <line key={l.p} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={band(l.p)} strokeWidth={2.5} />; })}
        {pts.filter((l) => l.surface || LABELS.has(l.p)).map((l) => { const [x, y] = xy(l.u, l.v);
          return <text key={`l${l.p}`} x={x + 3} y={y - 3} fontSize={8} fill="#d1d5db">{l.surface ? "sfc" : l.p}</text>; })}
        {storm && (() => { const [x, y] = xy(storm[0], storm[1]);
          return <g><rect x={x - 4} y={y - 4} width={8} height={8} fill="none" stroke="#f3f4f6" strokeWidth={1.5} />
            <text x={x + 6} y={y + 10} fontSize={9} fill="#f3f4f6">LM</text></g>; })()}
      </svg>
      <p className="text-[11px] text-muted">
        Anillos cada 10 m/s; tramos claros hasta 850 hPa, grises hasta 500 hPa, oscuros por encima. LM: movimiento de tormenta
        Bunkers left-mover (convención del hemisferio sur, calculado por el motor). Etiquetas en 1000, 850, 700, 500, 300 y 200 hPa (sfc = 10 m).
      </p>
    </figure>
  );
}
