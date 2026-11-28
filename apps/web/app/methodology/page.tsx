import { ArrowLeft, Bike } from "lucide-react";
import Link from "next/link";

export default function MethodologyPage() {
  return (
    <main className="shell methodology-page">
      <header className="topbar">
        <Link className="brand" href="/">
          <span className="brand-mark">V</span>
          <span>
            VELO<span className="muted">ATLAS</span>
            <small>MONTRÉAL · MOBILITY RESEARCH</small>
          </span>
        </Link>
        <Link className="topnav methodology-back" href="/">
          <ArrowLeft size={14} /> Atlas
        </Link>
      </header>
      <article className="methodology-content">
        <p className="eyebrow">DATA &amp; INTERPRETATION</p>
        <h1>
          What the evidence
          <br />
          <em>can and cannot say.</em>
        </h1>
        <div className="methodology-disclosure">
          <strong>Current release:</strong> the application uses an illustrative
          synthetic fixture only. It contains no observed BIXI, OpenStreetMap,
          or municipal data and produces no empirical findings.
        </div>

        <section>
          <h2>Observed and modeled quantities</h2>
          <p>
            BIXI origin–destination records describe trip endpoints and
            timestamps; they do not reveal the paths riders took. Assigning OD
            trips to network segments produces a modeled flow, not an observed
            trajectory. Any modeled flow must be labeled and accompanied by its
            route-assignment assumptions.
          </p>
        </section>
        <section>
          <h2>Time alignment and sources</h2>
          <p>
            OpenStreetMap and municipal infrastructure records describe features
            at source-specific times. An extraction date does not establish when
            a feature first existed. Historical trip comparisons require aligned
            infrastructure snapshots or an explicit statement of the temporal
            limitation. Keep source representations, identifiers, and licenses
            distinct.
          </p>
        </section>
        <section>
          <h2>Infrastructure interpretation</h2>
          <p>
            Missing OSM tags indicate unknown classification, not necessarily
            absent infrastructure. Graph connectivity measures reachability
            under documented graph assumptions; it does not measure road safety.
            An infrastructure/activity mismatch is a descriptive screening
            result, not a standalone recommendation for construction.
          </p>
        </section>
        <section>
          <h2>Statistical interpretation</h2>
          <p>
            Infrastructure and bike-share activity can both reflect station
            capacity, population, employment, land use, public transport,
            weather, and other factors. Observational correlation and regression
            cannot establish that infrastructure caused differences in activity.
            Empirical models should disclose their sample construction,
            available covariates, missingness, uncertainty, diagnostics, and
            sensitivity checks.
          </p>
        </section>
        <section>
          <h2>Data currently shown</h2>
          <p>
            The demo station positions are schematic canvas coordinates, not
            latitude and longitude. Counts, lengths, classifications, and
            connectivity flags are fixture values included to exercise the
            interface. They are not measurements of Montréal streets or BIXI
            trips.
          </p>
        </section>
        <Link className="methodology-return" href="/">
          <Bike size={15} /> Return to the atlas
        </Link>
      </article>
    </main>
  );
}
