"""
proto-iam-acceleration dispatch-surrogate adapter.

Converts the held-out (inputs, LP activity, surrogate activity) pair files
produced by notebooks/dump_ensemble_pairs*.py into IAMC-format CSVs, so the
dispatch surrogates can be validated by the same suite as the published
IAM emulators.

The pair files are .npz with:
    x        (n, 2*n_tech + 2)  17 costs, 17 capacities, grid efficiency, demand
    y_lp     (n, n_tech)        LP dispatch activity, GWh/yr
    iso3     (n,)               country of each row
    techs    (n_tech,)          technology names
    <name>   (n, n_tech)        surrogate activity for each checkpoint, GWh/yr

Mapping to IAMC
---------------
    Model     the same value for both files ('proto-iam'). The source is the
              file, not the Model column: the validation suite pairs rows on
              (Model, Scenario, Region), so encoding the source here would
              stop every pair from matching.
    Scenario  row index within the held-out split
    Region    iso3
    Year      a single placeholder year — a dispatch problem is a snapshot,
              not a trajectory, so the year carries no meaning here
    Variable  Secondary Energy|Electricity|<tech>   dispatched activity
              Capacity|Electricity|<tech>           the activity ceiling
              Final Energy|Electricity              demand

Technology costs are not emitted: there is no IAMC variable that carries
them honestly. Capacity and demand are, because they contextualise an
output that may be plausible on its own but inconsistent with its inputs.

Activity, capacity and demand are converted from GWh/yr to EJ/yr so the
suite's canonical units apply without further conversion.

Usage:
    python adapters/proto_iam_adapter.py \\
        --pairs adapted-data/proto_iam_sinkhorn_pairs.npz \\
        --emulator sinkhorn_K128_6000ep \\
        --run_id sinkhorn_01 --out_dir adapted-data/
"""

import sys
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "checks"))
from utils import long_to_iamc

GWH_TO_EJ    = 3.6e-6
PLACEHOLDER_YEAR = 2050


def build_canonical_long(activity, caps, demand, iso3, techs, model) -> pd.DataFrame:
    """One long-format frame for a single source (the LP or one surrogate)."""
    n = len(activity)
    scen = np.arange(n).astype(str)
    frames = []

    def block(values, variables, unit):
        return pd.DataFrame({
            "Model":    np.repeat(model, values.size),
            "Scenario": np.tile(scen, values.shape[1]),
            "Region":   np.tile(iso3, values.shape[1]),
            "Year":     PLACEHOLDER_YEAR,
            "Variable": np.repeat(variables, n),
            "Value":    values.T.ravel(),
            "Units":    unit,
        })

    frames.append(block(activity * GWH_TO_EJ,
                        [f"Secondary Energy|Electricity|{t}" for t in techs], "EJ/yr"))
    frames.append(block(caps * GWH_TO_EJ,
                        [f"Capacity|Electricity|{t}" for t in techs], "EJ/yr"))
    frames.append(block((demand * GWH_TO_EJ).reshape(-1, 1),
                        ["Final Energy|Electricity"], "EJ/yr"))
    return pd.concat(frames, ignore_index=True)


def run(pairs: str, emulator: str, run_id: str, out_dir: str = "adapted-data") -> dict:
    d = np.load(pairs, allow_pickle=True)
    if emulator not in d.files:
        raise SystemExit(f"'{emulator}' not in {pairs}. Available: "
                         f"{[k for k in d.files if k not in ('x','y_lp','iso3','techs')]}")

    x, y_lp = d["x"], d["y_lp"]
    iso3    = d["iso3"].astype(str)
    techs   = [str(t) for t in d["techs"]]
    n_tech  = len(techs)
    caps, demand = x[:, n_tech:2 * n_tech], x[:, -1]

    print(f"  [proto_iam_adapter] {len(x):,} rows, {len(np.unique(iso3))} countries, "
          f"{n_tech} technologies.")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = {}
    for label, activity in [("predictions", d[emulator]), ("ground_truth", y_lp)]:
        long = build_canonical_long(np.asarray(activity, float), caps, demand,
                                    iso3, techs, "proto-iam")
        path = out / f"{run_id}_{label}.csv"
        long_to_iamc(long).to_csv(path, index=False)
        written[label] = str(path)
        print(f"  [proto_iam_adapter] wrote {path} ({len(long):,} long rows)")
    return written


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    p.add_argument("--pairs",    required=True, help="Path to a proto_iam_*_pairs.npz file")
    p.add_argument("--emulator", required=True, help="Checkpoint key inside the npz")
    p.add_argument("--run_id",   required=True, help="Run identifier for the output CSVs")
    p.add_argument("--out_dir",  default="adapted-data", help="Where to write the CSVs")
    a = p.parse_args()
    run(a.pairs, a.emulator, a.run_id, a.out_dir)


if __name__ == "__main__":
    main()
