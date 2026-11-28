# Limitations

The current release is a local interaction demo, not an empirical study.

- Every station, count, length, connection, and network link displayed by the app comes from a synthetic fixture.
- The map is schematic, not geographically accurate or scaled.
- The locally acquired BIXI 2024 archive is normalized to Parquet, but the observed records are not loaded into PostGIS or served by the application. No OSM, municipal, census, weather, or other covariates have been ingested.
- The application does not calculate historical station matches, geographic accessibility, routes, regression estimates, or spatial statistics. The BIXI 2024 source has station names and coordinates but no stable IDs; station identity resolution is therefore unresolved.
- Atlas API responses use in-memory data. An optional pgx readiness check exists, but the API does not query the database. Authentication, rate limiting, and production deployment setup are not implemented.
- The interface has not received a formal WCAG 2.2 AA audit or cross-browser/device review.

Demonstration values are not research evidence. If observed data are added, interpretation must account for temporal mismatch, confounding, missing infrastructure tags, unobserved routes, and the distinction between connectivity and safety. Origin–destination records do not identify paths ridden, and low bike-share activity does not by itself measure cycling demand.
