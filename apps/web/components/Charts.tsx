"use client";
import { Area, CartesianGrid, ComposedChart, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer,
  Tooltip, XAxis, YAxis } from "recharts";

export interface ChartPoint { t: number; v: number | null }

const fmtHour = (t: number) =>
  new Intl.DateTimeFormat("es-CL", { timeZone: "America/Santiago", day: "2-digit", hour: "2-digit", hour12: false }).format(t);

export function Sparkline({ data, now }: { data: ChartPoint[]; now: number }) {
  return (
    <div className="h-10 w-full" aria-hidden>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 2, right: 0, bottom: 2, left: 0 }}>
          <XAxis dataKey="t" type="number" domain={["dataMin", "dataMax"]} hide />
          <YAxis hide domain={["auto", "auto"]} />
          <ReferenceLine x={now} stroke="#9ca3af" strokeDasharray="2 2" />
          <Line dataKey="v" stroke="#e5e7eb" strokeWidth={1.25} dot={false} connectNulls={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SeriesChart({ data, now, unit, label }: { data: ChartPoint[]; now: number; unit: string; label: string }) {
  const max = data.length ? data[data.length - 1].t : now;
  return (
    <figure>
      <figcaption className="mb-1 text-sm">{label} ({unit})</figcaption>
      <div className="h-48 w-full">
        <ResponsiveContainer>
          <ComposedChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: -12 }}>
            <CartesianGrid stroke="#374151" strokeDasharray="3 3" />
            <XAxis dataKey="t" type="number" domain={["dataMin", "dataMax"]} tickFormatter={fmtHour} stroke="#9ca3af" fontSize={11} />
            <YAxis stroke="#9ca3af" fontSize={11} domain={["auto", "auto"]} />
            <ReferenceArea x1={now} x2={max} fill="#9ca3af" fillOpacity={0.08} />
            <ReferenceLine x={now} stroke="#e5e7eb" label={{ value: "ahora", fill: "#e5e7eb", fontSize: 11, position: "top" }} />
            <Tooltip labelFormatter={(t) => fmtHour(Number(t))} formatter={(v) => (v === null ? "Sin dato" : `${v} ${unit}`)}
              contentStyle={{ background: "#1f2937", border: "1px solid #374151" }} />
            <Area dataKey="v" stroke="none" fill="#64748B" fillOpacity={0.15} isAnimationActive={false} />
            <Line dataKey="v" stroke="#e5e7eb" strokeWidth={1.5} dot={false} connectNulls={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
