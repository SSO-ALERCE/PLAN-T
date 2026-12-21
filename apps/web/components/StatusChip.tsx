import { STATUS_ICON, STATUS_LABEL, fmtAge, type LiveStatus } from "@/lib/format";

const tone: Record<LiveStatus, string> = {
  operativa: "border-ok text-lime-300",
  degradada: "border-warn text-yellow-300",
  caida: "border-bad text-red-300",
  sin_ingesta: "border-line text-muted",
  pendiente: "border-line text-muted",
};

export function StatusChip({ name, status, latest }: { name: string; status: LiveStatus; latest: string | null }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs ${tone[status]}`}
      title={`${name}: ${STATUS_LABEL[status]} · último dato ${fmtAge(latest)}`}>
      <span aria-hidden>{STATUS_ICON[status]}</span>
      <span className="text-gray-200">{name}</span>
      <span>{STATUS_LABEL[status]}</span>
    </span>
  );
}
