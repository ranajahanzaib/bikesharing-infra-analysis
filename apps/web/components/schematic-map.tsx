"use client";

import type { AtlasDataset } from "@/lib/types";
import type { KeyboardEvent } from "react";

interface SchematicMapProps {
  data: AtlasDataset;
  selectedStationId: string | null;
  onSelect: (id: string) => void;
}

export function SchematicMap({
  data,
  selectedStationId,
  onSelect,
}: SchematicMapProps) {
  const stations = new Map(
    data.stations.map((station) => [station.id, station]),
  );
  const activateWithKeyboard = (
    event: KeyboardEvent<SVGGElement>,
    id: string,
  ) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect(id);
    }
  };

  return (
    <section className="map-canvas" aria-label="Schematic network diagram">
      <div className="river-shape" aria-hidden="true" />
      <div className="map-label map-label-west" aria-hidden="true">
        CANAL DISTRICT <span className="muted">DEMO</span>
      </div>
      <div className="map-label map-label-east" aria-hidden="true">
        EAST LOOP <span className="muted">DEMO</span>
      </div>
      <svg
        className="schematic-svg"
        viewBox="0 0 650 350"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label={`Schematic demonstration network with ${data.stations.length} synthetic stations. Locations are not geographically accurate.`}
      >
        {data.segments.map((segment) => {
          const from = stations.get(segment.a);
          const to = stations.get(segment.b);
          if (!from || !to) return null;
          return (
            <path
              key={`${segment.a}-${segment.b}-${segment.class}`}
              className={`network-edge ${segment.class}`}
              d={`M${from.x} ${from.y} L${to.x} ${to.y}`}
            />
          );
        })}
        {data.stations.map((station) => (
          // biome-ignore lint/a11y/useSemanticElements: SVG station groups provide keyboard-operable data markers.
          <g
            key={station.id}
            className="station-node"
            transform={`translate(${station.x} ${station.y})`}
            tabIndex={0}
            role="button"
            aria-pressed={selectedStationId === station.id}
            aria-label={`${station.name}, ${station.trips} illustrative trips, ${station.protected_km} illustrative protected kilometres`}
            onClick={() => onSelect(station.id)}
            onKeyDown={(event) => activateWithKeyboard(event, station.id)}
          >
            <circle className="station-halo" r="15" />
            <circle r="6" />
            <text x="10" y="-9">
              {station.name}
            </text>
          </g>
        ))}
      </svg>
      <div className="map-footnote">
        SCHEMATIC LAYOUT · NOT TO SCALE · NO GEOGRAPHIC ACCURACY
      </div>
    </section>
  );
}
