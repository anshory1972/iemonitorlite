"""Export the precomputed lookup tables to JSON for the static (no-server) site.

Reads data/errors.parquet + data/incidence.parquet and writes docs/data/
year_{y}.json files consumed by the browser app. All rate derivation goes
through applib (the same code the Streamlit version ran), so displayed
numbers are identical: pct = Python round(x, 1), counts = Python round(x),
None where a denominator is zero (encoded as JSON null).

Usage:  python build/export_static.py
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import applib

YEARS = ["2026", "2025", "2024", "2023"]
CUTOFFS = range(1, 11)


def clean(values):
    return [None if (v is None or (isinstance(v, float) and math.isnan(v))) else v
            for v in values]


def slice_payload(errors, year, program, cutoff, cond):
    """One program-setting: nat [ee, ie]; prov [[ee],[ie]]; dist [[ee],[ie],[eecnt],[iecnt]]."""
    settings = dict(pkh_decile=cutoff if program == "PKH" else 1,
                    use_comp_pkh=bool(cond),
                    bpnt_decile=cutoff, pbi_decile=cutoff, pip_decile=cutoff)
    nat_row = applib._slice(errors, year, program, cutoff, cond, "nat").iloc[0]
    nat = [
        round(nat_row["w_ee"] / nat_row["w_tgt"] * 100, 1) if nat_row["w_tgt"] > 0 else None,
        round(nat_row["w_ie"] / nat_row["w_rec"] * 100, 1) if nat_row["w_rec"] > 0 else None,
    ]
    prov = applib._program_frame(errors, year, program, settings, "prov", applib.PROV_KEYS)
    dist = applib._program_frame(errors, year, program, settings, "dist", applib.DIST_KEYS)
    return {
        "nat": nat,
        "prov": [clean(prov[f"EE_{program}"].tolist()),
                 clean(prov[f"IE_{program}"].tolist())],
        "dist": [clean(dist[f"EE_{program}"].tolist()),
                 clean(dist[f"IE_{program}"].tolist()),
                 clean(dist[f"EE_{program}_hh"].tolist()),
                 clean(dist[f"IE_{program}_hh"].tolist())],
    }, prov, dist


def main():
    errors = pd.read_parquet(ROOT / "data" / "errors.parquet")
    incidence = pd.read_parquet(ROOT / "data" / "incidence.parquet")
    out_dir = ROOT / "docs" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)

    for year in YEARS:
        err = {}
        prov_dim = dist_dim = None
        for program in applib.PROGRAMS:
            conds = (1, 0) if program == "PKH" else (0,)
            for cond in conds:
                for cutoff in CUTOFFS:
                    key = f"{program}_{cutoff}_{cond}" if program == "PKH" else f"{program}_{cutoff}"
                    payload, prov, dist = slice_payload(errors, year, program, cutoff, cond)
                    err[key] = payload
                    if prov_dim is None:
                        prov_dim = {"prov": prov["prov"].tolist(),
                                    "provname": prov["provname"].tolist()}
                        dist_dim = {"prov": dist["prov"].tolist(),
                                    "kab": dist["kab"].tolist(),
                                    "provname": dist["provname"].tolist(),
                                    "kabname": dist["kabname"].tolist(),
                                    "pcode": dist["pcode"].tolist()}
                    else:
                        assert dist["pcode"].tolist() == dist_dim["pcode"], \
                            f"{year} {key}: district order differs"

        inc = {}
        for program in applib.PROGRAMS:
            g = applib.incidence_frame(incidence, year, program)
            assert g["decile"].tolist() == list(range(1, 11))
            inc[program] = [round(v, 4) for v in g["pct"].tolist()]

        payload = {"year": year, "prov": prov_dim, "dist": dist_dim,
                   "err": err, "incidence": inc}
        out = out_dir / f"year_{year}.json"
        out.write_text(json.dumps(payload, separators=(",", ":"),
                                  ensure_ascii=False), encoding="utf-8")
        print(f"{out.name}: {out.stat().st_size / 1024:.0f} KB, "
              f"{len(err)} setting slices, {len(dist_dim['pcode'])} districts")


if __name__ == "__main__":
    main()
