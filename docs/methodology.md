# Research interpretation

The current fixture is synthetic and supports interface interaction only. It cannot support conclusions about Montréal, BIXI activity, cycling access, or infrastructure-demand alignment.

## Observed and modeled quantities

BIXI origin–destination records describe trip endpoints and timestamps; they do not reveal the paths riders took. Assigning OD trips to network segments produces a modeled flow, not an observed trajectory. Such estimates must remain labeled as modeled and include their route-assignment assumptions.

OpenStreetMap and municipal infrastructure are time-specific source records. An extract's download date does not establish the historical date when a feature existed. Comparisons with historical trips require aligned infrastructure snapshots or explicit temporal limitations.

## Infrastructure interpretation

Missing infrastructure tags indicate unknown classification, not necessarily absent infrastructure. Graph connectivity measures reachability under stated graph and routing assumptions; it is not a road-safety measure. An infrastructure/activity mismatch is a descriptive screening result, not a standalone recommendation for construction.

## Statistical interpretation

Infrastructure and bike-share activity can both reflect station capacity, population, employment, land use, public transport, weather, and other factors. Observational correlation and regression cannot establish that infrastructure caused differences in activity. Any empirical model should disclose its sample construction, available covariates, missingness, uncertainty, diagnostics, and sensitivity checks. Statistical adjustment cannot remove unmeasured confounding by itself.
