import { getSources } from "@/lib/data";

export async function Footer() {
  let attributions: { id: string; text: string; url: string }[] = [];
  try {
    attributions = (await getSources())
      .filter((s) => s.attribution && ["operativa", "degradada", "caida"].includes(s.registry_status))
      .map((s) => ({ id: s.source_id, text: s.attribution as string, url: s.doc_url }));
  } catch {
    /* el encabezado ya informa la caída de la base */
  }
  const unique = attributions.filter((a, i) => attributions.findIndex((b) => b.text === a.text) === i);
  return (
    <footer className="mt-8 border-t border-line px-4 py-4 text-xs text-muted">
      <p className="mb-1">Atribuciones:</p>
      <ul className="flex flex-wrap gap-x-4 gap-y-1">
        {unique.map((a) => (
          <li key={a.id}><a className="underline" href={a.url} target="_blank" rel="noopener noreferrer">{a.text}</a></li>
        ))}
        <li>Mapa base © <a className="underline" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">colaboradores de OpenStreetMap</a></li>
      </ul>
      <p className="mt-2">Sistema experimental. No es un sistema oficial. Uso de datos NOAA sin implicar respaldo de NOAA.</p>
    </footer>
  );
}
