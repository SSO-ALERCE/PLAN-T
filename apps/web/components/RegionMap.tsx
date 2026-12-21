"use client";
import "leaflet/dist/leaflet.css";
import Link from "next/link";
import { CircleMarker, MapContainer, Popup, TileLayer, Tooltip } from "react-leaflet";

export interface MapPoint {
  slug: string; name: string; commune: string | null; lat: number; lon: number;
  flashes3h: number | null; glmComplete: boolean | null;
}

// Sin ICF todavía (Fase 2): todos los puntos en gris pizarra con texto; el color no transmite nivel.
export default function RegionMap({ points }: { points: MapPoint[] }) {
  return (
    <MapContainer center={[-41.9, -73.0]} zoom={7} scrollWheelZoom={false}
      className="h-[60vh] min-h-[360px] w-full rounded border border-line" aria-label="Mapa de la región de Los Lagos">
      <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' />
      {points.map((p) => (
        <CircleMarker key={p.slug} center={[p.lat, p.lon]} radius={8}
          pathOptions={{ color: "#e5e7eb", weight: 1.5, fillColor: "#64748B", fillOpacity: 0.9 }}>
          <Tooltip direction="top">{p.name}</Tooltip>
          <Popup>
            <strong>{p.name}</strong>
            <br />Comuna: {p.commune ?? "sin asignar (faltan límites oficiales)"}
            <br />Rayos GLM 3 h: {p.flashes3h === null ? "Sin dato" : p.flashes3h}
            {p.glmComplete === false ? " (ventanas incompletas)" : ""}
            <br /><Link href={`/ubicacion/${p.slug}`}>Ver detalle</Link>
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
