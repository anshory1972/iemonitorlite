# Indonesia Social Protection Targeting Monitor (lite)

Streamlit dashboard tracking targeting accuracy (exclusion / inclusion errors)
of Indonesia's four main social protection programs — PKH, BPNT, PBI, PIP —
from Susenas March 2023 / 2024 / 2025.

This is the **precomputed** version of
[iemonitorm](https://github.com/anshory1972/iemonitorm). Instead of shipping
survey microdata (~1.5M rows per year) and aggregating on every interaction,
all possible aggregates are computed offline into small lookup tables:

| file | contents | size |
|---|---|---|
| `data/errors.parquet` | weighted sums (target / recipient / EE / IE) per year × program × decile cutoff × PKH-conditionality × geography (national, 34–38 provinces, 514 districts) | ~2.3 MB |
| `data/incidence.parquet` | % receiving by welfare decile per year × program | 120 rows |
| `data/indonesia_adm2.geojson` | district boundaries, topology-preserving simplified (2.68 → 1.18 MB) | ~1.2 MB |

The app's memory footprint drops from ~1–3 GB to well under 100 MB, which
keeps it stable within Streamlit Community Cloud's resource limits. No
household- or individual-level microdata is distributed with the app.

## Run locally

```
pip install -r requirements.txt
streamlit run app.py
```

## Rebuild the lookup tables (new survey round)

The build scripts read the microdata parquets (`susmar{year}.parquet`,
`susmar{year}ind.parquet`) from a local path that is **not** part of this repo:

```
python build/precompute.py --rawdata <path-to-microdata> --out data
python build/simplify_geojson.py --src <path-to-full-geojson> --out data/indonesia_adm2.geojson
python build/verify_against_old.py --rawdata <path-to-microdata>   # equivalence check
```

`verify_against_old.py` replays the original in-memory pipeline against the
lookup path across a grid of target settings and asserts exact agreement
(values, None/NaN positions, row order) for national, province, and district
outputs. Add the new year to `YEARS` in `build/precompute.py` and to the year
radio + methodology block in `app.py`.

## Deploy (Streamlit Community Cloud)

share.streamlit.io → **New app** → repository `anshory1972/iemonitorlite`,
branch `main`, main file `app.py` → Deploy.

## Contact

arief.yusuf@dewanekonomi.go.id — Dewan Ekonomi Nasional
