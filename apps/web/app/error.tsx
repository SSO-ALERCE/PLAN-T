"use client";
export default function Error({ error }: { error: Error }) {
  return (
    <div role="alert" className="rounded border border-bad p-3">
      <p className="font-semibold">✕ No se pudieron cargar los datos.</p>
      <p className="text-sm text-muted">{error.message}. No se muestran valores provisionales.</p>
    </div>
  );
}
