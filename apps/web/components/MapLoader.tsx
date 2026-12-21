"use client";
import dynamic from "next/dynamic";
import type { MapPoint } from "./RegionMap";

const RegionMap = dynamic(() => import("./RegionMap"), {
  ssr: false,
  loading: () => <div className="h-[60vh] min-h-[360px] w-full animate-pulse rounded bg-surface" aria-busy="true" />,
});

export function MapLoader({ points }: { points: MapPoint[] }) {
  return <RegionMap points={points} />;
}
