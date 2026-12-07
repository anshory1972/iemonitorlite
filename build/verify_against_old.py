"""Equivalence check: original in-memory pipeline vs precomputed lookup path.

Old side: verbatim copy of the compute section from ieedashboardm/app.py
(lines 156-165 loaders, 221-321 flags/sums/groupbys/merges), parameterized.
New side: the actual production path (applib + data/*.parquet).

Runs 3 years x (default settings + N seeded-random settings) and asserts
national dict, province frame, district frame, and incidence all match,
including None/NaN positions and row order.

Usage:  python build/verify_against_old.py   (reads rawdata/, built by prep/run_prep.ps1)
"""
import argparse
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import applib

# ── OLD PIPELINE (verbatim from ieedashboardm/app.py) ────────────────────────

HH_AGG = ["w_pkh_tgt", "w_bpnt_tgt", "w_pkh_rec", "w_bpnt_rec",
          "w_ee_pkh", "w_ie_pkh", "w_ee_bpnt", "w_ie_bpnt"]
IND_AGG = ["w_pbi_tgt", "w_pbi_rec", "w_ee_pbi", "w_ie_pbi",
           "w_pip_tgt", "w_pip_rec", "w_ee_pip", "w_ie_pip"]


def hh_rates_row(row):
    return pd.Series({
        "EE_PKH":     round(row["w_ee_pkh"]  / row["w_pkh_tgt"]  * 100, 1) if row["w_pkh_tgt"]  > 0 else None,
        "IE_PKH":     round(row["w_ie_pkh"]  / row["w_pkh_rec"]  * 100, 1) if row["w_pkh_rec"]  > 0 else None,
        "EE_BPNT":    round(row["w_ee_bpnt"] / row["w_bpnt_tgt"] * 100, 1) if row["w_bpnt_tgt"] > 0 else None,
        "IE_BPNT":    round(row["w_ie_bpnt"] / row["w_bpnt_rec"] * 100, 1) if row["w_bpnt_rec"] > 0 else None,
        "EE_PKH_hh":  round(row["w_ee_pkh"]),
        "IE_PKH_hh":  round(row["w_ie_pkh"]),
        "EE_BPNT_hh": round(row["w_ee_bpnt"]),
        "IE_BPNT_hh": round(row["w_ie_bpnt"]),
    })


def ind_rates_row(row):
    return pd.Series({
        "EE_PBI":    round(row["w_ee_pbi"] / row["w_pbi_tgt"] * 100, 1) if row["w_pbi_tgt"] > 0 else None,
        "IE_PBI":    round(row["w_ie_pbi"] / row["w_pbi_rec"] * 100, 1) if row["w_pbi_rec"] > 0 else None,
        "EE_PBI_hh": round(row["w_ee_pbi"]),
        "IE_PBI_hh": round(row["w_ie_pbi"]),
        "EE_PIP":    round(row["w_ee_pip"] / row["w_pip_tgt"] * 100, 1) if row["w_pip_tgt"] > 0 else None,
        "IE_PIP":    round(row["w_ie_pip"] / row["w_pip_rec"] * 100, 1) if row["w_pip_rec"] > 0 else None,
        "EE_PIP_hh": round(row["w_ee_pip"]),
        "IE_PIP_hh": round(row["w_ie_pip"]),
    })


def groupby_hh(grp_df, *keys):
    sums = grp_df.groupby(list(keys))[HH_AGG].sum().reset_index()
    rates = sums[HH_AGG].apply(hh_rates_row, axis=1)
    return pd.concat([sums[list(keys)], rates], axis=1)


def groupby_ind(grp_df, *keys):
    sums = grp_df.groupby(list(keys))[IND_AGG].sum().reset_index()
    rates = sums[IND_AGG].apply(ind_rates_row, axis=1)
    return pd.concat([sums[list(keys)], rates], axis=1)


def old_pipeline(df_hh_raw, df_ind_raw, pkh_decile, use_comp_pkh,
                 bpnt_decile, pbi_decile, pip_decile):
    df = df_hh_raw.copy()
    pkh_tgt = ((df["decile"] <= pkh_decile) & (df["comp_pkh"] == 1)) if use_comp_pkh \
        else (df["decile"] <= pkh_decile)
    bpnt_tgt = df["decile"] <= bpnt_decile
    wh = df["wh"]
    df["w_pkh_tgt"] = pkh_tgt.astype(int) * wh
    df["w_bpnt_tgt"] = bpnt_tgt.astype(int) * wh
    df["w_pkh_rec"] = df["receive_pkh"] * wh
    df["w_bpnt_rec"] = df["receive_bpnt"] * wh
    df["w_ee_pkh"] = ((df["receive_pkh"] == 0) & pkh_tgt).astype(int) * wh
    df["w_ie_pkh"] = ((df["receive_pkh"] == 1) & ~pkh_tgt).astype(int) * wh
    df["w_ee_bpnt"] = ((df["receive_bpnt"] == 0) & bpnt_tgt).astype(int) * wh
    df["w_ie_bpnt"] = ((df["receive_bpnt"] == 1) & ~bpnt_tgt).astype(int) * wh

    df_ind = df_ind_raw.copy()
    pbi_tgt = df_ind["decile"] <= pbi_decile
    pip_tgt = (df_ind["decile"] <= pip_decile) & (df_ind["pip_age"] == 1)
    wi = df_ind["wi"]
    df_ind["w_pbi_tgt"] = pbi_tgt.astype(int) * wi
    df_ind["w_pbi_rec"] = df_ind["receive_pbi"] * wi
    df_ind["w_ee_pbi"] = ((df_ind["receive_pbi"] == 0) & pbi_tgt).astype(int) * wi
    df_ind["w_ie_pbi"] = ((df_ind["receive_pbi"] == 1) & ~pbi_tgt).astype(int) * wi
    df_ind["w_pip_tgt"] = pip_tgt.astype(int) * wi
    df_ind["w_pip_rec"] = df_ind["receive_pip"] * wi
    df_ind["w_ee_pip"] = ((df_ind["receive_pip"] == 0) & pip_tgt).astype(int) * wi
    df_ind["w_ie_pip"] = ((df_ind["receive_pip"] == 1) & ~pip_tgt).astype(int) * wi

    hh_nat = df[HH_AGG].sum()
    ind_nat = df_ind[IND_AGG].sum()
    nat_m = {
        "EE_PKH":  (hh_nat["w_ee_pkh"]  / hh_nat["w_pkh_tgt"]  * 100) if hh_nat["w_pkh_tgt"]  > 0 else None,
        "IE_PKH":  (hh_nat["w_ie_pkh"]  / hh_nat["w_pkh_rec"]  * 100) if hh_nat["w_pkh_rec"]  > 0 else None,
        "EE_BPNT": (hh_nat["w_ee_bpnt"] / hh_nat["w_bpnt_tgt"] * 100) if hh_nat["w_bpnt_tgt"] > 0 else None,
        "IE_BPNT": (hh_nat["w_ie_bpnt"] / hh_nat["w_bpnt_rec"] * 100) if hh_nat["w_bpnt_rec"] > 0 else None,
        "EE_PBI":  (ind_nat["w_ee_pbi"] / ind_nat["w_pbi_tgt"] * 100) if ind_nat["w_pbi_tgt"] > 0 else None,
        "IE_PBI":  (ind_nat["w_ie_pbi"] / ind_nat["w_pbi_rec"] * 100) if ind_nat["w_pbi_rec"] > 0 else None,
        "EE_PIP":  (ind_nat["w_ee_pip"] / ind_nat["w_pip_tgt"] * 100) if ind_nat["w_pip_tgt"] > 0 else None,
        "IE_PIP":  (ind_nat["w_ie_pip"] / ind_nat["w_pip_rec"] * 100) if ind_nat["w_pip_rec"] > 0 else None,
    }

    prov_hh = groupby_hh(df, "prov", "provname")
    prov_ind = groupby_ind(df_ind, "prov", "provname")
    prov_df = prov_hh.merge(
        prov_ind[["prov", "EE_PBI", "IE_PBI", "EE_PBI_hh", "IE_PBI_hh",
                  "EE_PIP", "IE_PIP", "EE_PIP_hh", "IE_PIP_hh"]],
        on="prov", how="left")

    dist_hh = groupby_hh(df, "prov", "kab", "provname", "kabname", "pcode")
    dist_ind = groupby_ind(df_ind, "prov", "kab", "provname", "kabname", "pcode")
    dist_df = dist_hh.merge(
        dist_ind[["prov", "kab", "EE_PBI", "IE_PBI", "EE_PBI_hh", "IE_PBI_hh",
                  "EE_PIP", "IE_PIP", "EE_PIP_hh", "IE_PIP_hh"]],
        on=["prov", "kab"], how="left")
    return nat_m, prov_df, dist_df


def old_incidence(df_hh_raw, df_ind_raw):
    def incid_hh(col):
        g = df_hh_raw.groupby("decile").apply(
            lambda x: (x[col] * x["wh"]).sum() / x["wh"].sum() * 100
        ).reset_index(name="pct")
        g["not_pct"] = 100 - g["pct"]
        return g

    def incid_ind(col, mask=None):
        d = df_ind_raw if mask is None else df_ind_raw[mask]
        g = d.groupby("decile").apply(
            lambda x: (x[col] * x["wi"]).sum() / x["wi"].sum() * 100
        ).reset_index(name="pct")
        g["not_pct"] = 100 - g["pct"]
        return g

    return {
        "PKH": incid_hh("receive_pkh"),
        "BPNT": incid_hh("receive_bpnt"),
        "PBI": incid_ind("receive_pbi"),
        "PIP": incid_ind("receive_pip", df_ind_raw["pip_age"] == 1),
    }


# ── COMPARISON ────────────────────────────────────────────────────────────────

METRIC_COLS = [f"{e}_{p}{s}" for p in ["PKH", "BPNT", "PBI", "PIP"]
               for e in ["EE", "IE"] for s in ["", "_hh"]]


def compare_frames(old, new, label):
    assert len(old) == len(new), f"{label}: row count {len(old)} vs {len(new)}"
    o = old.reset_index(drop=True)
    n = new.reset_index(drop=True)
    key = "prov" if "kab" not in o.columns else None
    assert (o["prov"].to_numpy() == n["prov"].to_numpy()).all(), f"{label}: prov order differs"
    if key is None:
        assert (o["kab"].to_numpy() == n["kab"].to_numpy()).all(), f"{label}: kab order differs"
    for col in METRIC_COLS:
        ov = pd.to_numeric(o[col], errors="coerce").to_numpy(dtype=float)
        nv = pd.to_numeric(n[col], errors="coerce").to_numpy(dtype=float)
        onan, nnan = np.isnan(ov), np.isnan(nv)
        assert (onan == nnan).all(), f"{label}.{col}: NaN positions differ"
        assert (ov[~onan] == nv[~nnan]).all(), \
            f"{label}.{col}: values differ, max abs diff " \
            f"{np.abs(ov[~onan] - nv[~nnan]).max()}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rawdata", default=str(Path(__file__).resolve().parents[1] / "rawdata"))
    ap.add_argument("--n-random", type=int, default=20)
    args = ap.parse_args()
    raw = Path(args.rawdata)
    data = Path(__file__).resolve().parents[1] / "data"

    errors = pd.read_parquet(data / "errors.parquet")
    incidence = pd.read_parquet(data / "incidence.parquet")

    rng = random.Random(42)
    settings_grid = [dict(pkh_decile=4, use_comp_pkh=True, bpnt_decile=5,
                          pbi_decile=5, pip_decile=4)]
    for _ in range(args.n_random):
        settings_grid.append(dict(
            pkh_decile=rng.randint(1, 10), use_comp_pkh=rng.random() < 0.5,
            bpnt_decile=rng.randint(1, 10), pbi_decile=rng.randint(1, 10),
            pip_decile=rng.randint(1, 10)))

    for year in ["2023", "2024", "2025", "2026"]:
        hh = pd.read_parquet(raw / f"susmar{year}.parquet")
        hh["pcode"] = "ID" + hh["prov"].astype(str).str.zfill(2) + hh["kab"].astype(str).str.zfill(2)
        ind = pd.read_parquet(raw / f"susmar{year}ind.parquet")
        ind["pcode"] = "ID" + ind["prov"].astype(str).str.zfill(2) + ind["kab"].astype(str).str.zfill(2)

        # incidence (settings-independent)
        old_inc = old_incidence(hh, ind)
        for program, og in old_inc.items():
            ng = applib.incidence_frame(incidence, year, program)
            assert np.allclose(og["pct"].to_numpy(), ng["pct"].to_numpy(),
                               rtol=1e-12, atol=0), f"{year} incidence {program}"

        for i, s in enumerate(settings_grid):
            nat_o, prov_o, dist_o = old_pipeline(
                hh, ind, s["pkh_decile"], s["use_comp_pkh"],
                s["bpnt_decile"], s["pbi_decile"], s["pip_decile"])
            nat_n = applib.national(errors, year, s)
            for k, vo in nat_o.items():
                vn = nat_n[k]
                assert (vo is None) == (vn is None), f"{year} s{i} nat {k}: None mismatch"
                if vo is not None:
                    assert abs(vo - vn) <= 1e-9 * max(1.0, abs(vo)), \
                        f"{year} s{i} nat {k}: {vo} vs {vn}"
            compare_frames(prov_o, applib.geo_frame(errors, year, s, "prov"),
                           f"{year} s{i} prov")
            compare_frames(dist_o, applib.geo_frame(errors, year, s, "dist"),
                           f"{year} s{i} dist")
        print(f"{year}: OK ({len(settings_grid)} settings, incidence, prov+dist frames)")

    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
