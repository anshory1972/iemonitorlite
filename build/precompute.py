"""Precompute all EE/IE aggregates for the IE/EE Monitor dashboard.

Reads Susenas microdata parquets (household + individual per year) and writes
small lookup tables that fully replace the microdata at app runtime:

  data/errors.parquet     raw weighted sums (w_tgt, w_rec, w_ee, w_ie) per
                          (year, program, cutoff, cond, geo_level, geography)
  data/incidence.parquet  % receiving by welfare decile per (year, program)

The flag / weighted-sum expressions are copied verbatim from the original
app.py (ieedashboardm) so the stored numbers come from the exact same code
path the live dashboard used.

Usage:
    python build/precompute.py        (reads rawdata/, built by prep/run_prep.ps1)
"""
import argparse
from pathlib import Path

import pandas as pd

YEARS = ["2023", "2024", "2025", "2026"]
CUTOFFS = range(1, 11)

HH_KEYS_PROV = ["prov", "provname"]
HH_KEYS_DIST = ["prov", "kab", "provname", "kabname", "pcode"]
SUM_COLS = ["w_tgt", "w_rec", "w_ee", "w_ie"]


def add_pcode(df):
    df["pcode"] = "ID" + df["prov"].astype(str).str.zfill(2) + df["kab"].astype(str).str.zfill(2)
    return df


def weighted_sums(df, tgt, rec, w):
    """Verbatim expressions from the original app.py lines 262-288."""
    out = pd.DataFrame(index=df.index)
    out["w_tgt"] = tgt.astype(int) * w
    out["w_rec"] = rec * w
    out["w_ee"] = ((rec == 0) & tgt).astype(int) * w
    out["w_ie"] = ((rec == 1) & ~tgt).astype(int) * w
    return out


def aggregate_levels(df, sums, year, program, cutoff, cond):
    """National (full-frame sum), province, district rows for one setting."""
    frame = pd.concat([df[HH_KEYS_DIST], sums], axis=1)
    rows = []

    nat = sums[SUM_COLS].sum()
    rows.append(pd.DataFrame([{
        "geo_level": "nat", "prov": pd.NA, "kab": pd.NA,
        "provname": pd.NA, "kabname": pd.NA, "pcode": pd.NA,
        **{c: nat[c] for c in SUM_COLS},
    }]))

    prov = frame.groupby(HH_KEYS_PROV)[SUM_COLS].sum().reset_index()
    prov["geo_level"] = "prov"
    prov["kab"] = pd.NA
    prov["kabname"] = pd.NA
    prov["pcode"] = pd.NA
    rows.append(prov)

    dist = frame.groupby(HH_KEYS_DIST)[SUM_COLS].sum().reset_index()
    dist["geo_level"] = "dist"
    rows.append(dist)

    out = pd.concat(rows, ignore_index=True)
    out["year"] = int(year)
    out["program"] = program
    out["cutoff"] = cutoff
    out["cond"] = cond
    return out


def build_errors(hh, ind, year):
    parts = []

    # PKH: household level, cutoff x conditionality
    for cond in (1, 0):
        gate = (hh["comp_pkh"] == 1) if cond else pd.Series(True, index=hh.index)
        for c in CUTOFFS:
            tgt = (hh["decile"] <= c) & gate
            sums = weighted_sums(hh, tgt, hh["receive_pkh"], hh["wh"])
            parts.append(aggregate_levels(hh, sums, year, "PKH", c, cond))

    # BPNT: household level
    for c in CUTOFFS:
        tgt = hh["decile"] <= c
        sums = weighted_sums(hh, tgt, hh["receive_bpnt"], hh["wh"])
        parts.append(aggregate_levels(hh, sums, year, "BPNT", c, 0))

    # PBI: individual level
    for c in CUTOFFS:
        tgt = ind["decile"] <= c
        sums = weighted_sums(ind, tgt, ind["receive_pbi"], ind["wi"])
        parts.append(aggregate_levels(ind, sums, year, "PBI", c, 0))

    # PIP: individual level, school-age filter always applied
    for c in CUTOFFS:
        tgt = (ind["decile"] <= c) & (ind["pip_age"] == 1)
        sums = weighted_sums(ind, tgt, ind["receive_pip"], ind["wi"])
        parts.append(aggregate_levels(ind, sums, year, "PIP", c, 0))

    return pd.concat(parts, ignore_index=True)


def build_incidence(hh, ind, year):
    """Verbatim incid_hh / incid_ind from the original app.py lines 604-617."""
    def incid_hh(col):
        g = hh.groupby("decile").apply(
            lambda x: (x[col] * x["wh"]).sum() / x["wh"].sum() * 100
        ).reset_index(name="pct")
        return g

    def incid_ind(col, mask=None):
        d = ind if mask is None else ind[mask]
        g = d.groupby("decile").apply(
            lambda x: (x[col] * x["wi"]).sum() / x["wi"].sum() * 100
        ).reset_index(name="pct")
        return g

    parts = []
    for program, g in [
        ("PKH", incid_hh("receive_pkh")),
        ("BPNT", incid_hh("receive_bpnt")),
        ("PBI", incid_ind("receive_pbi")),
        ("PIP", incid_ind("receive_pip", ind["pip_age"] == 1)),
    ]:
        g = g.copy()
        g["year"] = int(year)
        g["program"] = program
        parts.append(g[["year", "program", "decile", "pct"]])
    return pd.concat(parts, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rawdata", default=str(Path(__file__).resolve().parents[1] / "rawdata"))
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    raw = Path(args.rawdata)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    err_parts, inc_parts = [], []
    for year in YEARS:
        hh = add_pcode(pd.read_parquet(raw / f"susmar{year}.parquet"))
        ind = add_pcode(pd.read_parquet(raw / f"susmar{year}ind.parquet"))
        print(f"{year}: hh={len(hh):,} ind={len(ind):,}")
        err_parts.append(build_errors(hh, ind, year))
        inc_parts.append(build_incidence(hh, ind, year))

    errors = pd.concat(err_parts, ignore_index=True)
    errors = errors.astype({
        "year": "int16", "program": "category", "cutoff": "int8",
        "cond": "int8", "geo_level": "category",
        "prov": "Int64", "kab": "Int64",
    })
    errors = errors[["year", "program", "cutoff", "cond", "geo_level",
                     "prov", "kab", "provname", "kabname", "pcode",
                     "w_tgt", "w_rec", "w_ee", "w_ie"]]
    errors.to_parquet(out / "errors.parquet", index=False)

    incidence = pd.concat(inc_parts, ignore_index=True)
    incidence.to_parquet(out / "incidence.parquet", index=False)

    print(f"errors.parquet: {len(errors):,} rows, "
          f"{(out / 'errors.parquet').stat().st_size / 1048576:.2f} MB")
    print(f"incidence.parquet: {len(incidence):,} rows")


if __name__ == "__main__":
    main()
