# Indonesia Social Protection Targeting Monitor (lite)

Dashboard tracking targeting accuracy (exclusion / inclusion errors) of
Indonesia's four main social protection programs — PKH, BPNT, PBI, PIP — from
Susenas March 2023 / 2024 / 2025.

**Live site:** https://anshory1972.github.io/iemonitorlite/

This is a **fully static site** — plain HTML/CSS/JavaScript in [`docs/`](docs/),
served by GitHub Pages. There is no server, no Python at runtime, nothing to
crash, sleep, or reboot. It supersedes both the microdata-shipping Streamlit
app ([iemonitorm](https://github.com/anshory1972/iemonitorm)) and the interim
Streamlit version of this repo (see git history).

## How it works

Every possible aggregate is precomputed offline — all combinations of
year × program × decile cutoff × PKH-conditionality × geography (national,
34–38 provinces, 514 districts). The browser just picks slices:

| file | contents |
|---|---|
| `data/errors.parquet` | raw weighted sums per setting × geography (source of truth, ~2.3 MB) |
| `docs/data/year_*.json` | display-ready EE/IE percentages and counts per setting (~560 KB/year) |
| `docs/data/indonesia_adm2.geojson` | district boundaries, topology-preserving simplified (2.68 → 1.18 MB) |
| `docs/vendor/plotly.min.js` | vendored Plotly.js for charts and choropleth maps |

No household- or individual-level microdata is distributed with the site.

## Build pipeline (offline, Python)

The microdata parquets (`susmar{year}.parquet`, `susmar{year}ind.parquet`)
live outside this repo. To rebuild after a new survey round:

```
pip install -r requirements.txt
python build/precompute.py --rawdata <path-to-microdata> --out data
python build/verify_against_old.py --rawdata <path-to-microdata>
python build/export_static.py
```

- `precompute.py` aggregates microdata into `data/errors.parquet` + `data/incidence.parquet`
  using expressions copied verbatim from the original dashboard.
- `verify_against_old.py` replays the original in-memory pipeline against the
  lookup path across a grid of target settings and asserts exact agreement.
- `export_static.py` derives the display values (via `applib.py`, the same
  derivation the verifier checks) into `docs/data/year_*.json`.
- `simplify_geojson.py` (optional; needs `topojson`) regenerates the simplified
  boundary file.

For a new year: add it to `YEARS` in `build/precompute.py` and
`build/export_static.py`, the year radio in `docs/index.html`, and
`METHOD_VARS` in `docs/app.js`.

## Local preview

```
python -m http.server 8600 --directory docs
```

## Deploy

GitHub Pages serves the `docs/` folder of `main`. Pushing to `main` is the
deployment — no other step needed.

## Contact

arief.yusuf@dewanekonomi.go.id — Dewan Ekonomi Nasional
