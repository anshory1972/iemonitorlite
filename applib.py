"""Derivation of dashboard frames from the precomputed lookup tables.

Shared by app.py (production path) and build/verify_against_old.py, so the
verifier exercises exactly the code the app runs.

Reproduces the original in-app pipeline bit-for-bit: rates use Python round()
(half-even) as the old row-wise apply did; zero denominators yield None; the
individual-level program columns are left-merged onto the household frame with
the same NaN propagation.
"""
import pandas as pd

HH_PROGRAMS = ["PKH", "BPNT"]
IND_PROGRAMS = ["PBI", "PIP"]
PROGRAMS = HH_PROGRAMS + IND_PROGRAMS

PROV_KEYS = ["prov", "provname"]
DIST_KEYS = ["prov", "kab", "provname", "kabname", "pcode"]


def _slice(errors, year, program, cutoff, cond, geo_level):
    m = (
        (errors["year"] == int(year))
        & (errors["program"] == program)
        & (errors["cutoff"] == cutoff)
        & (errors["cond"] == cond)
        & (errors["geo_level"] == geo_level)
    )
    return errors.loc[m]


def _settings_for(program, settings):
    if program == "PKH":
        return settings["pkh_decile"], int(settings["use_comp_pkh"])
    return settings[f"{program.lower()}_decile"], 0


def national(errors, year, settings):
    """Replicates nat_m (original app.py lines 291-302): unrounded ratios."""
    nat = {}
    for program in PROGRAMS:
        cutoff, cond = _settings_for(program, settings)
        row = _slice(errors, year, program, cutoff, cond, "nat").iloc[0]
        nat[f"EE_{program}"] = (row["w_ee"] / row["w_tgt"] * 100) if row["w_tgt"] > 0 else None
        nat[f"IE_{program}"] = (row["w_ie"] / row["w_rec"] * 100) if row["w_rec"] > 0 else None
    return nat


def _rate_cols(sliced, program):
    """Replicates hh_rates_row / ind_rates_row for one program's slice."""
    out = pd.DataFrame(index=sliced.index)
    out[f"EE_{program}"] = [
        round(e / t * 100, 1) if t > 0 else None
        for e, t in zip(sliced["w_ee"], sliced["w_tgt"])
    ]
    out[f"IE_{program}"] = [
        round(i / r * 100, 1) if r > 0 else None
        for i, r in zip(sliced["w_ie"], sliced["w_rec"])
    ]
    out[f"EE_{program}_hh"] = [round(e) for e in sliced["w_ee"]]
    out[f"IE_{program}_hh"] = [round(i) for i in sliced["w_ie"]]
    return out


def _program_frame(errors, year, program, settings, geo_level, keys):
    cutoff, cond = _settings_for(program, settings)
    s = _slice(errors, year, program, cutoff, cond, geo_level)
    sort_keys = ["prov"] if geo_level == "prov" else ["prov", "kab"]
    s = s.sort_values(sort_keys).reset_index(drop=True)
    frame = s[keys].copy()
    if "prov" in frame.columns:
        frame["prov"] = frame["prov"].astype("int64")
    if "kab" in frame.columns:
        frame["kab"] = frame["kab"].astype("int64")
    return pd.concat([frame, _rate_cols(s, program)], axis=1)


def geo_frame(errors, year, settings, geo_level):
    """Replicates prov_df / dist_df (original app.py lines 304-320).

    Household frame column order matches the old groupby_hh output
    (EE_PKH, IE_PKH, EE_BPNT, IE_BPNT, then the _hh counts), and the
    individual-level metric columns are left-merged on prov(/kab).
    """
    keys = PROV_KEYS if geo_level == "prov" else DIST_KEYS
    merge_on = ["prov"] if geo_level == "prov" else ["prov", "kab"]

    pkh = _program_frame(errors, year, "PKH", settings, geo_level, keys)
    bpnt = _program_frame(errors, year, "BPNT", settings, geo_level, keys)
    hh = pkh.merge(bpnt.drop(columns=[k for k in keys if k not in merge_on]),
                   on=merge_on, how="left")
    hh = hh[keys + ["EE_PKH", "IE_PKH", "EE_BPNT", "IE_BPNT",
                    "EE_PKH_hh", "IE_PKH_hh", "EE_BPNT_hh", "IE_BPNT_hh"]]

    for program in IND_PROGRAMS:
        p = _program_frame(errors, year, program, settings, geo_level, keys)
        hh = hh.merge(
            p[merge_on + [f"EE_{program}", f"IE_{program}",
                          f"EE_{program}_hh", f"IE_{program}_hh"]],
            on=merge_on, how="left",
        )
    return hh


def incidence_frame(incidence, year, program):
    """Replicates incid_hh / incid_ind output: decile, pct, not_pct."""
    m = (incidence["year"] == int(year)) & (incidence["program"] == program)
    g = incidence.loc[m, ["decile", "pct"]].sort_values("decile").reset_index(drop=True)
    g["not_pct"] = 100 - g["pct"]
    return g
