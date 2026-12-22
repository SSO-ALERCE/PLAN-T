"use client";
import "leaflet/dist/leaflet.css";
import Link from "next/link";
import { CircleMarker, MapContainer, Popup, TileLayer, Tooltip } from "react-leaflet";

export interface MapPoint {
  slug: string; name: string; commune: string | null; lat: number; lon: number;
  flashes3h: number | null; glmComplete: boolean | null;
  icf: number | null; icfLabel: string; color: string;
}

// Color del nivel del ICF vigente; el valor y el nivel van siempre en texto (tooltip y popup).
export default function RegionMap({ points }: { points: MapPoint[] }) {
  return (
    <MapContainer center={[-41.9, -73.0]} zoom={7} scrollWheelZoom={false}
      className="h-[60vh] min-h-[360px] w-full rounded border border-line" aria-label="Mapa de la región de Los Lagos">
      <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' />
      {points.map((p) => (
        <CircleMarker key={p.slug} center={[p.lat, p.lon]} radius={8}
          pathOptions={{ color: "#e5e7eb", weight: 1.5, fillColor: p.color, fillOpacity: 0.9 }}>
          <Tooltip direction="top">{p.name} · ICF {p.icf === null ? p.icfLabel : `${Math.round(p.icf)} (${p.icfLabel})`}</Tooltip>
          <Popup>
            <strong>{p.name}</strong>
            <br />ICF: {p.icf === null ? p.icfLabel : `${Math.round(p.icf)}/100 · ${p.icfLabel}`}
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
