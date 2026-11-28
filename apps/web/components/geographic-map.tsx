"use client";

import type { FeatureCollection } from "@/lib/types";
import { GeoJsonLayer } from "@deck.gl/layers";
import { MapLibreOverlay } from "@deck.gl/maplibre";
import {
  Map as MapLibreMap,
  NavigationControl,
  setWorkerUrl,
} from "maplibre-gl";
import { useEffect, useRef } from "react";

setWorkerUrl(
  new URL(
    "maplibre-gl/dist/maplibre-gl-worker.mjs",
    import.meta.url,
  ).toString(),
);

interface GeographicMapProps {
  data: FeatureCollection;
  onSelectStation: (id: string) => void;
}

export function GeographicMap({ data, onSelectStation }: GeographicMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const map = new MapLibreMap({
      container,
      center: [-73.5673, 45.5019],
      zoom: 11,
      minZoom: 9,
      maxZoom: 18,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "background",
            type: "background",
            paint: { "background-color": "#142522" },
          },
        ],
      },
      attributionControl: false,
    });
    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    const overlay = new MapLibreOverlay({
      interleaved: true,
      layers: [
        new GeoJsonLayer({
          id: "veloatlas-infrastructure",
          data,
          pickable: true,
          stroked: true,
          filled: false,
          pointType: "circle",
          lineWidthUnits: "pixels",
          pointRadiusUnits: "pixels",
          getLineWidth: 2.5,
          getPointRadius: 6,
          getLineColor: (feature) =>
            feature.properties?.class === "protected"
              ? [191, 233, 131, 230]
              : feature.properties?.class === "painted"
                ? [96, 216, 188, 230]
                : [135, 154, 145, 220],
          getFillColor: [192, 237, 130, 230],
          onClick: ({ object }) => {
            const id =
              object?.properties?.station_id ?? object?.properties?.stationId;
            if (id !== undefined && id !== null) onSelectStation(String(id));
          },
        }),
      ],
    });
    map.addControl(overlay);

    return () => map.remove();
  }, [data, onSelectStation]);

  return (
    <section
      ref={containerRef}
      className="maplibre-container"
      aria-label="Cycling network map"
    />
  );
}
