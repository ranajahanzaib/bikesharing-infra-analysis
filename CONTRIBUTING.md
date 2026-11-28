# Contributing to VeloAtlas

Contributions that improve the demonstration, source inspection, documentation, accessibility, or research integrity are welcome. The application currently uses synthetic data only; changes must not present fixture values as observed findings.

## Development setup

Install the Go version declared in [`go.mod`](go.mod), Node.js 22, pnpm 10.6.3, and Python 3.10 or later. Then install the locked frontend dependencies:

```sh
git clone https://github.com/ranajahanzaib/bikesharing-infra-analysis.git
cd bikesharing-infra-analysis
make setup
make demo
```

The demonstration is available at `http://localhost:3000`; the Go API listens on port 8080 by default. To inspect a local CSV, TSV, or ZIP file, use `python3 pipelines/acquisition/inspect_sources.py --help`.

## Before opening a pull request

Run the checks relevant to your change:

```sh
make test
make lint
make build
make test-e2e
```

Include focused tests for changed behavior. Describe what was changed, how it was checked, and any limits that matter to users. Do not include downloaded trip records, credentials, private data, or generated build artifacts.

## Data and research standards

- Preserve dataset provenance, license, source identifiers, effective dates, and schema details.
- Inspect actual source files before introducing field mappings; do not infer undocumented columns.
- Keep synthetic, observed, and modeled values distinguishable in code, API responses, maps, and prose.
- Do not claim that infrastructure caused activity differences from observational comparisons.
- Do not describe origin–destination records as observed routes or connectivity metrics as safety scores.
- Keep public-source downloads opt-in and compliant with their access policies.

Open an issue for bugs or feature proposals. Pull requests should explain the user-facing effect and include relevant verification results.
