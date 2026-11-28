"use client";

import type { Station } from "@/lib/types";
import {
  createColumnHelper,
  tableFeatures,
  useTable,
} from "@tanstack/react-table";
import { scaleLinear } from "d3";
import { type KeyboardEvent, useMemo } from "react";

const features = tableFeatures({});
const helper = createColumnHelper<typeof features, Station>();
const columns = helper.columns([
  helper.accessor("name", {
    header: "STATION",
    cell: (info) => (
      <span>
        <span className="station-id">{info.row.original.id}</span>　
        {info.getValue()}
      </span>
    ),
  }),
  helper.accessor("trips", {
    header: "ILLUSTRATIVE TRIPS",
    cell: (info) => <span>{info.getValue().toLocaleString()}</span>,
  }),
  helper.accessor("protected_km", {
    header: "DEMO PROTECTED KM",
    cell: (info) => <span>{info.getValue().toFixed(1)} km</span>,
  }),
  helper.accessor("connected", {
    header: "FIXTURE GRAPH",
    cell: (info) => (
      <span className="connectivity">
        <i className={info.getValue() ? "connected-dot" : "disconnected-dot"} />
        {info.getValue() ? "Connected" : "Isolated"}
      </span>
    ),
  }),
]);

interface StationTableProps {
  stations: Station[];
  selectedStationId: string | null;
  onSelect: (id: string) => void;
}

export function StationTable({
  stations,
  selectedStationId,
  onSelect,
}: StationTableProps) {
  const table = useTable({ features, columns, data: stations });
  const maximum = Math.max(1, ...stations.map((station) => station.trips));
  const width = useMemo(
    () => scaleLinear().domain([0, maximum]).range([0, 100]),
    [maximum],
  );
  const activateWithKeyboard = (
    event: KeyboardEvent<HTMLTableRowElement>,
    id: string,
  ) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect(id);
    }
  };

  return (
    <section className="table-section" aria-labelledby="station-table-title">
      <div className="table-heading">
        <div>
          <h2 id="station-table-title">Station sample</h2>
          <p>Fixture values only · select a row to highlight a station.</p>
        </div>
        <span className="station-id">{stations.length} SHOWN</span>
      </div>
      <div className="station-table-wrap">
        <table className="station-table">
          <thead>
            {table.getHeaderGroups().map((group) => (
              <tr key={group.id}>
                {group.headers.map((header) => (
                  <th key={header.id} scope="col">
                    {header.isPlaceholder ? null : (
                      <table.FlexRender header={header} />
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                tabIndex={0}
                aria-selected={selectedStationId === row.original.id}
                onClick={() => onSelect(row.original.id)}
                onKeyDown={(event) =>
                  activateWithKeyboard(event, row.original.id)
                }
              >
                {row.getAllCells().map((cell, index) => (
                  <td key={cell.id}>
                    {index === 1 && (
                      <span
                        className="table-bar"
                        style={{
                          width: `${width(cell.getValue() as number)}%`,
                        }}
                        aria-hidden="true"
                      />
                    )}
                    <table.FlexRender cell={cell} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {stations.length === 0 && (
          <div className="empty-state">No stations match these filters.</div>
        )}
      </div>
    </section>
  );
}
