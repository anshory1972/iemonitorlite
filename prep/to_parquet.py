"""Convert the Stata CSV exports into the parquet files build/precompute.py reads.

    python prep/to_parquet.py --years 2023 2024 2025

Reads  rawdata/susmar<year>.csv and rawdata/susmar<year>ind.csv
Writes rawdata/susmar<year>.parquet and rawdata/susmar<year>ind.parquet
"""
import argparse
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", required=True)
    ap.add_argument("--dir", default=str(REPO / "rawdata"))
    args = ap.parse_args()
    d = Path(args.dir)

    for year in args.years:
        for stem in (f"susmar{year}", f"susmar{year}ind"):
            df = pd.read_csv(d / f"{stem}.csv")
            df.to_parquet(d / f"{stem}.parquet", index=False)
            print(f"{stem}.parquet: {len(df):,} rows, {df.shape[1]} columns")


if __name__ == "__main__":
    main()
