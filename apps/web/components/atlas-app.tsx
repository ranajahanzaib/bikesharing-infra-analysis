"use client";

import { ActivityChart } from "@/components/activity-chart";
import { SchematicMap } from "@/components/schematic-map";
import { StationTable } from "@/components/station-table";
import { Button } from "@/components/ui/button";
import { getAtlas } from "@/lib/api";
import { useAtlasStore } from "@/lib/atlas-store";
import type { FeatureCollection } from "@/lib/types";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  Bike,
  CircleAlert,
  ExternalLink,
  MapPin,
  RotateCcw,
  Search,
} from "lucide-react";
import { motion } from "motion/react";
import dynamic from "next/dynamic";
import { useDeferredValue, useEffect } from "react";

const GeographicMap = dynamic(
  () =>
    import("@/components/geographic-map").then(
      (module) => module.GeographicMap,
    ),
  {
    ssr: false,
    loading: () => (
      <div
        className="map-canvas loading-shimmer"
        role="status"
        aria-label="Loading geographic map"
      />
    ),
  },
);

export function AtlasApp() {
  const search = useAtlasStore((state) => state.search);
  const minTrips = useAtlasStore((state) => state.minTrips);
  const selectedStationId = useAtlasStore((state) => state.selectedStationId);
  const setSearch = useAtlasStore((state) => state.setSearch);
  const setMinTrips = useAtlasStore((state) => state.setMinTrips);
  const selectStation = useAtlasStore((state) => state.selectStation);
  const reset = useAtlasStore((state) => state.reset);
  const deferredSearch = useDeferredValue(search);
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ["atlas", deferredSearch, minTrips],
    queryFn: () => getAtlas({ query: deferredSearch, minTrips }),
    placeholderData: keepPreviousData,
  });

  useEffect(() => {
    if (
      data &&
      selectedStationId &&
      !data.stations.some((station) => station.id === selectedStationId)
    ) {
      selectStation(null);
    }
  }, [data, selectedStationId, selectStation]);

  const stations = data?.stations ?? [];
  const selectedStation = stations.find(
    (station) => station.id === selectedStationId,
  );
  const totalTrips = stations.reduce(
    (total, station) => total + station.trips,
    0,
  );
  const connectedCount = stations.filter((station) => station.connected).length;
  const connectedShare = stations.length
    ? Math.round((connectedCount / stations.length) * 100)
    : 0;
  const isSynthetic = data?.metadata.evidence_quality === "synthetic_demo";
  const geographicData = data?.geojson as FeatureCollection | undefined;

  return (
    <div className="shell">
      <header className="topbar">
        <a className="brand" href="#top" aria-label="VeloAtlas home">
          <span className="brand-mark">V</span>
          <span>
            VELO<span className="muted">ATLAS</span>
            <small>MONTRÉAL · MOBILITY RESEARCH</small>
          </span>
        </a>
        <nav className="topnav" aria-label="Main navigation">
          <span>Atlas</span>
          <a href="#methods">Methodology</a>
        </nav>
        <div className="topbar-status">
          <i className="status-dot" />
          DEMONSTRATION
        </div>
      </header>

      <main id="top">
        <section className="intro">
          <div>
            <p className="eyebrow">
              CYCLING NETWORK INTELLIGENCE　/　01 — ATLAS
            </p>
            <h1>
              Street networks.
              <br />
              <em>Human movement.</em>
            </h1>
            <p className="lede">
              Explore how cycling infrastructure and shared-bike activity can be
              studied together—with their limits and source provenance in view.
            </p>
          </div>
          <div className="period-card">
            <span>RESEARCH WINDOW</span>
            <strong>Demonstration</strong>
            <small>No observed period loaded</small>
          </div>
        </section>

        <section className="disclosure" aria-live="polite">
          <span className="disclosure-mark" aria-hidden="true">
            !
          </span>
          <div className="disclosure-copy">
            <strong>
              {data?.label ??
                "SYNTHETIC DEMONSTRATION — NOT OBSERVED BIXI OR OSM DATA"}
            </strong>
            <p>
              {data?.description ??
                "Illustrative values and schematic locations only. No real research results are represented."}
            </p>
          </div>
          <span className="disclosure-badge">
            {isFetching ? "UPDATING" : "SYNTHETIC DATA"}
          </span>
        </section>

        <section
          className="workspace"
          id="atlas"
          aria-label="Interactive cycling network atlas"
        >
          <aside className="filters" aria-label="Atlas filters">
            <h2 className="section-title">
              <span className="section-index">01</span>Explore
            </h2>
            <label className="field-label" htmlFor="station-search">
              Find a station
            </label>
            <div className="search-box">
              <Search size={15} aria-hidden="true" />
              <input
                id="station-search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Name or station ID"
                autoComplete="off"
              />
            </div>

            <label className="field-label range-head" htmlFor="min-trips">
              <span>Minimum demo activity</span>
              <output htmlFor="min-trips">{minTrips}</output>
            </label>
            <input
              className="range-input"
              id="min-trips"
              type="range"
              min="0"
              max="350"
              step="1"
              value={minTrips}
              onChange={(event) => setMinTrips(Number(event.target.value))}
              aria-label="Minimum illustrative trips per station"
            />
            <div className="range-labels">
              <span>0 trips</span>
              <span>350 trips</span>
            </div>

            <div className="divider" />
            <h3 className="legend-heading">
              NETWORK CLASS <span className="muted">· illustrative</span>
            </h3>
            <ul className="legend-list" aria-label="Network class legend">
              <li className="legend-entry">
                <i className="legend-line protected" />
                Protected track
              </li>
              <li className="legend-entry">
                <i className="legend-line painted" />
                Painted lane
              </li>
              <li className="legend-entry">
                <i className="legend-line shared" />
                Shared route
              </li>
            </ul>
            <div className="method-note">
              <strong>Interpret with care</strong>
              <p>
                Activity counts are not cycling demand. OD records do not show
                paths ridden. Graph connectivity is not a safety measure.
              </p>
            </div>
          </aside>

          <section className="map-panel" aria-label="Network map">
            <div className="map-toolbar">
              <div className="map-title">
                <MapPin size={14} color="var(--lime)" aria-hidden="true" />
                <span>
                  {geographicData ? "Geographic network" : "Network atlas"}
                </span>
                <small className="map-subtitle">
                  {geographicData
                    ? "MONTRÉAL · DATA GEOMETRY"
                    : "SCHEMATIC · NOT TO SCALE"}
                </small>
              </div>
              <Button
                variant="outline"
                size="sm"
                className="map-reset"
                onClick={reset}
              >
                <RotateCcw size={12} aria-hidden="true" />
                Reset
              </Button>
            </div>
            {error ? (
              <div className="empty-state" role="alert">
                <div>
                  <CircleAlert size={20} />
                  <p>{error.message}</p>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void refetch()}
                  >
                    Retry
                  </Button>
                </div>
              </div>
            ) : isPending ? (
              <div
                className="map-canvas loading-shimmer"
                role="status"
                aria-label="Loading atlas"
              />
            ) : geographicData && !isSynthetic ? (
              <GeographicMap
                data={geographicData}
                onSelectStation={selectStation}
              />
            ) : data ? (
              <SchematicMap
                data={data}
                selectedStationId={selectedStationId}
                onSelect={selectStation}
              />
            ) : null}
            <div className="map-footer">
              <span>
                <strong>{stations.length}</strong> stations shown
              </span>
              <span>
                {isSynthetic
                  ? "Illustrative fixture · not geographic"
                  : "Source metadata provided by API"}
              </span>
            </div>
          </section>

          <aside className="insights" aria-label="Summary metrics">
            <h2 className="section-title">
              <span className="section-index">02</span>At a glance
            </h2>
            <div className="metric">
              <span className="metric-label">STATIONS IN VIEW</span>
              <strong className="metric-value">
                {isPending ? "—" : stations.length.toLocaleString()}
              </strong>
              <small className="metric-caption">
                {isSynthetic ? "Synthetic sample only" : "Filtered result"}
              </small>
            </div>
            <div className="metric">
              <span className="metric-label">ILLUSTRATIVE ACTIVITY</span>
              <strong className="metric-value">
                {isPending ? "—" : totalTrips.toLocaleString()}
              </strong>
              <small className="metric-caption">
                Fixture trips, not observations
              </small>
            </div>
            <div className="metric">
              <span className="metric-label">CONNECTED IN FIXTURE</span>
              <strong className="metric-value">
                {isPending || !stations.length ? "—" : `${connectedShare}%`}
              </strong>
              <small className="metric-caption">
                Graph label, not a safety score
              </small>
            </div>

            <motion.div
              className="selection-card"
              key={selectedStation?.id ?? "none"}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.16 }}
              aria-live="polite"
            >
              {selectedStation ? (
                <>
                  <p className="selection-name">{selectedStation.name}</p>
                  <p className="selection-detail">
                    {selectedStation.trips} illustrative trips ·{" "}
                    {selectedStation.protected_km.toFixed(1)} illustrative km.
                    <br />
                    {selectedStation.connected
                      ? "Connected in fixture graph."
                      : "Isolated in fixture graph."}
                  </p>
                </>
              ) : (
                <p className="selection-detail">
                  Select a station in the diagram or table to inspect its
                  illustrative values.
                </p>
              )}
            </motion.div>

            <h3 className="chart-heading">ACTIVITY &amp; INFRASTRUCTURE</h3>
            <p className="chart-subheading">
              Illustrative fixture values · separate axes
            </p>
            <ActivityChart stations={stations} />
          </aside>
        </section>

        {!error && !isPending && data && (
          <StationTable
            stations={stations}
            selectedStationId={selectedStationId}
            onSelect={selectStation}
          />
        )}

        <section className="research-note" id="methods">
          <div>
            <p className="eyebrow">RESEARCH PRINCIPLE</p>
            <h2>
              Association is a starting point,
              <br />
              <em>not a causal answer.</em>
            </h2>
          </div>
          <p>
            Observed OD records do not reveal routes taken. Present-day
            infrastructure cannot stand in for historical conditions without
            aligned snapshots. Station capacity, land use, transit, population,
            weather, and other factors can influence both infrastructure and
            activity.
          </p>
          <a className="research-link" href="/methodology">
            Read the methodology <ExternalLink size={11} aria-hidden="true" />
          </a>
        </section>
      </main>

      <footer className="site-footer">
        <span>
          <Bike size={12} aria-hidden="true" /> VELOATLAS{" "}
          <span className="muted">· RESEARCH PROTOTYPE</span>
        </span>
        <span>Montréal mobility, studied responsibly.</span>
        <span>
          <a
            href="https://bixi.com/en/open-data"
            target="_blank"
            rel="noreferrer"
          >
            BIXI open data
          </a>{" "}
          ·{" "}
          <a
            href="https://www.openstreetmap.org/copyright"
            target="_blank"
            rel="noreferrer"
          >
            OpenStreetMap attribution
          </a>
        </span>
      </footer>
    </div>
  );
}
