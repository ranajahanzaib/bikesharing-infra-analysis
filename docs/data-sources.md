# Data sources

The web demonstration does not serve or analyze third-party data. A BIXI Montréal 2024 archive has been acquired locally and processed to ignored Parquet outputs as described in [the data pipeline](data-pipeline.md); those outputs are not connected to the API or UI. No OSM, municipal, or supplementary sources have been loaded.

Potential research inputs include [BIXI Montréal open data](https://bixi.com/en/open-data), [OpenStreetMap](https://www.openstreetmap.org/), and the [City of Montréal cycling network dataset](https://open.canada.ca/data/en/dataset/5ea29f40-1b5b-4f34-85b3-7c67088ff536). These are independent sources. Their terms, attribution requirements, schemas, and temporal coverage must be assessed from the source documentation before use.

BIXI schemas can differ across release years. OpenStreetMap extraction time and the effective date of a historical snapshot are separate metadata. Municipal records should retain their own source IDs and provenance rather than replacing OSM records.

Potential supplementary data include census population and boundaries, employment, land use, transit stops, weather, neighbourhood boundaries, parks, destinations, and historical infrastructure. The application has no adapters for these sources. Any added dataset should retain its license and provenance independently; missing optional data should remain missing rather than being synthesized without clear labeling.

No dataset license is included under the software's MIT license. Derived database obligations and attribution requirements depend on the source terms and should be documented alongside any released data product.
