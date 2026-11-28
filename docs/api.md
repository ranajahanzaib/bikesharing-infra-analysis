# Demonstration API

The API serves an in-memory synthetic fixture. Response schemas are in [openapi.yaml](openapi.yaml). The contract documents the current demo and does not define a real-data service.

## Health and readiness

- `GET /api/v1/health` and `GET /api/health` report that the process is responding in synthetic-demo mode.
- `GET /api/v1/ready` reports fixture readiness and, when `DATABASE_URL` is configured, checks the database connection. It does not indicate observed-data availability. Database failure returns HTTP 503.

## Metadata routes

- `GET /api/v1/datasets` identifies the synthetic fixture and its record count.
- `GET /api/v1/coverage` returns null dates because observed-data coverage is unavailable.
- `GET /api/v1/data-quality` states that observed-data quality metrics are not applicable.
- `GET /api/v1/overview` computes summary totals from the fixture.
- `GET /api/v1/filters` describes the filters supported by the interface.

## `GET /api/v1/atlas`

Returns a synthetic-data label, provenance metadata, station fixtures, and schematic links.

Query parameters:

- `q`: case-insensitive search across synthetic station names and IDs.
- `min_trips`: minimum illustrative trip count; must be a non-negative integer.

Invalid query values return structured HTTP 400 JSON errors. Unknown API routes return structured HTTP 404 errors. Non-GET API requests return structured HTTP 405 errors. Every value in this API is demonstration data, not an observed measurement.
