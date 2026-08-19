"""Topology-preserving simplification of the district geojson.

Shared borders are simplified identically (topojson arcs), so districts do not
develop slivers or gaps. Coordinates are rounded to 4 decimals (~11 m).

Usage:
    python build/simplify_geojson.py --src C:/WORK/ieedashboardm/data/indonesia_adm2.geojson \
        --out data/indonesia_adm2.geojson --epsilon 0.01

Requires build-time deps: pip install topojson shapely
"""
import argparse
import json
from pathlib import Path

import topojson


def round_coords(obj, ndigits=4):
    if isinstance(obj, list):
        if obj and isinstance(obj[0], (int, float)):
            return [round(v, ndigits) for v in obj]
        return [round_coords(v, ndigits) for v in obj]
    return obj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=r"C:\WORK\ieedashboardm\data\indonesia_adm2.geojson")
    ap.add_argument("--out", default="data/indonesia_adm2.geojson")
    ap.add_argument("--epsilon", type=float, default=0.01)
    args = ap.parse_args()

    src = json.loads(Path(args.src).read_text(encoding="utf-8"))
    n_src = len(src["features"])
    pcodes_src = {f["properties"]["pcode"] for f in src["features"]}

    topo = topojson.Topology(src, prequantize=100000)
    simplified = json.loads(
        topo.toposimplify(args.epsilon, prevent_oversimplify=True).to_geojson()
    )

    for f in simplified["features"]:
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
        # keep only the properties the app uses
        f["properties"] = {k: f["properties"][k]
                           for k in ("pcode", "district", "province")
                           if k in f["properties"]}

    n_out = len(simplified["features"])
    pcodes_out = {f["properties"]["pcode"] for f in simplified["features"]}
    empty = [f["properties"]["pcode"] for f in simplified["features"]
             if not f["geometry"] or not f["geometry"].get("coordinates")]
    assert n_out == n_src, f"feature count changed: {n_src} -> {n_out}"
    assert pcodes_out == pcodes_src, "pcode set changed"
    assert not empty, f"empty geometries: {empty[:10]}"

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(simplified, separators=(",", ":")), encoding="utf-8")
    print(f"features: {n_out}, size: {Path(args.src).stat().st_size/1048576:.2f} MB "
          f"-> {out.stat().st_size/1048576:.2f} MB (epsilon={args.epsilon})")


if __name__ == "__main__":
    main()
