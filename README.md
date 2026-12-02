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

## Full rebuild from raw Susenas

The pipeline has two halves. **`prep/`** (Stata + Python) turns raw Susenas
files into the analysis files `rawdata/susmar{year}.parquet` and
`rawdata/susmar{year}ind.parquet`. **`build/`** (Python) turns those into the
aggregates the site serves. `rawdata/` is git-ignored: microdata never goes to
GitHub.

### What is where

| | in git | location |
|---|---|---|
| Per-year inputs and variable codes | yes | `prep/years/{year}.do` |
| Shared Stata computation (deciles, flags, PKH eligibility) | yes | `prep/iemonitor_prep.do` |
| Poverty lines by province × urban/rural, province and district names | yes | `prep/lookup/plmar{year}.dta`, `provname{year}.dta`, `kabname{year}.dta` |
| Full-resolution district boundaries | yes | `data/indonesia_adm2_full.geojson` |
| Raw Susenas (confidential) | **no** | `C:\data\susenas\` (or wherever `-Susenas` points) |
| Analysis files built from it | **no** | `rawdata/` |

Raw Susenas files used (copy these between machines on a private drive, keeping
the folder layout under the Susenas root):

```
2023\blok43_11_94.dta
2023\KOR\kor23_rt_rev20231222.dta
2023\KOR\kor23_ind_merge.dta
sus2024\ssn202403_kp_blok43.dta
sus2024\ssn202403_kor_rt.dta
sus2024\ssn202403_kor_ind_merged.dta
2025\blok43_appendall.dta
2025\KOR25RT.dta
2025\KOR25IND_merge.dta
```

### Steps

```
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File prep\run_prep.ps1      # raw Susenas -> rawdata\*.parquet
python build/precompute.py                                       # rawdata -> data/errors.parquet, incidence.parquet
python build/verify_against_old.py                               # cross-check against the original dashboard code
python build/export_static.py                                    # data -> docs/data/year_*.json
python -m http.server 8600 --directory docs                      # look, then push to main to publish
```

`run_prep.ps1` checks that every input file exists, then runs all years in
**one** headless Stata launch (`StataMP-64.exe /e do ...`; never `-b`, which on
Windows opens the GUI with modal dialogs). Options: `-Years 2025` for one year,
`-Susenas E:\susenas` for another raw-data root, `-Stata <path>` for another
Stata install (or set `SUSENAS_DIR` / `STATA_EXE`). The Stata log is
`rawdata\_run.log`.

To fix a mistake in a past year: edit `prep/years/{year}.do` (inputs, codes) or
`prep/iemonitor_prep.do` (the computation, all years), then rerun the steps.
`verify_against_old.py` compares with the original dashboard's code on the same
`rawdata/`, so it checks the build half, not the Stata half.

### Adding a new survey year (e.g. March 2026)

1. Put the raw files under the Susenas root, e.g. `C:\data\susenas\2026\`.
2. Copy `prep/years/2025.do` to `prep/years/2026.do`; update the file paths and
   check every variable code against the 2026 questionnaire (BPS renumbered
   blocks in 2025).
3. Add `prep/lookup/plmar2026.dta` (BPS March 2026 poverty lines; columns
   `R101 R105 povline`), and `provname2026.dta` / `kabname2026.dta` (copy 2025's
   if no regions changed).
4. `prep\run_prep.ps1 -Years 2026`.
5. Add 2026 to `YEARS` in `build/precompute.py` and `build/export_static.py`,
   to the year radio in `docs/index.html`, and to `METHOD_VARS`, `VAR_ROWS`,
   `VAR_YEARS` in `docs/app.js`. `build/verify_against_old.py` lists its years
   separately; add 2026 there too.
6. If district boundaries changed, update `data/indonesia_adm2_full.geojson`
   and rerun `build/simplify_geojson.py`.
7. Run the build steps above.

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
