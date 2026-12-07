"""
Propensity score (pMSE) — source discrimination.

Trains a classifier to separate emulator output from its reference set. If the
emulator is faithful, the classifier cannot do better than chance.

Two statistics, both computed out-of-fold:

    pMSE = mean((p_hat - c)^2)      p_hat = P(row came from the emulator)
                                    c     = the emulator's share of rows (0.5 here)
    AUC                             area under the ROC curve

**Lower is better for both.** AUC 0.5 and pMSE 0.0 mean the emulator is
indistinguishable from its reference; AUC 1.0 means trivially separable. This
is the only check in the suite whose criterion runs this way round — see
`passed` at the end of run().

Belongs to Quadrant I (output x statistical fidelity), family 'Distribution
comparison'. It is a multivariate two-sample test of the joint distribution,
complementing per-variable tests.

Snapping
--------
A simulator with corner solutions returns exact zeros (a technology below the
water level is dispatched at exactly zero); a smooth emulator never does. A
classifier wins on that alone, with no economic content involved. To separate
representational tells from real structural error, values below a threshold
share of a yardstick are set to exactly zero in BOTH classes before
the classifier sees them, and the check is run across a range of thresholds.

Snap both classes or neither. Treating only one side leaves the untreated
side's small non-zeros as a new tell and makes the score worse.

Each variable is normalised by the largest aggregate it sits within that is
present in the data; where it sits within nothing, it is normalised by itself.
Then anything below the threshold is zeroed.

    - 'A|B' is divided by 'A' in the same (scenario, region, year), where 'A'
      is in the data. This is the share of the system the variable serves, and
      'off' means contributing negligibly to that system rather than to
      itself.
    - --snap_denominator names an aggregate for variables whose system is not
      their '|' parent, e.g. 'Final Energy|Electricity' for dispatch output,
      where no variable is a parent of the others.
    - Otherwise the variable's own typical value is used: its median absolute
      value over non-zero entries, pooled across both classes. Non-zero
      matters: a technology absent in most regions is zero most of the time,
      so its plain median is zero and no threshold would apply.

The self fallback is conservative by construction. A variable's own scale is
smaller than any aggregate containing it, so the threshold is stricter and
less is snapped. It can leave a tell in place but never remove one, so a
reported gap is a lower bound on how concentrated a failure is.

Requires ground truth and scikit-learn. Skipped if either is missing.

Usage (standalone):
    python checks/common/propensity_score.py \\
        --predictions adapted-data/shin_01_predictions.csv \\
        --ground_truth adapted-data/shin_01_ground_truth.csv \\
        --run_id shin_01

    python checks/common/propensity_score.py ... \\
        --snap_thresholds 0 0.0001 0.001 0.01 --snap_headline 0.001
"""

from typing import Optional
import sys
from pathlib import Path
import argparse
import pandas as pd
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils import load_csv, normalize_to_canonical, make_out_dir, save_check_outputs

# Defaults
SNAP_THRESHOLDS = [0.0, 1e-4, 1e-3, 1e-2]   # share of the snap yardstick
SNAP_HEADLINE   = 1e-3                      # 0.1%; 1% forgives materially large values
PASS_AUC        = 0.60                      # at the headline threshold
MIN_SCENARIOS   = 30                        # per class, below which the check is skipped
N_REPEATS       = 5
N_FOLDS         = 5


def _wide(long: pd.DataFrame, region: str) -> pd.DataFrame:
    """
    Canonical long -> one row per scenario, columns 'Variable@Year'.

    The row key is (Model, Scenario) and, where regions are kept, Region --
    the IAMC scenario identity, since scenario names repeat across models. The
    two classes are distinguished by which file a row came from, so an adapter
    must give both files the SAME Model value or pairing will never match.

    region='all' keeps every region and folds it into the row key, which is
    what a cross-region dataset needs (one dispatch problem per country-sample
    rather than one trajectory per scenario). Otherwise rows are filtered to
    the named region.
    """
    if str(region).lower() == "all":
        df = long
        key = (df["Model"].astype(str) + "|" + df["Scenario"].astype(str)
               + "|" + df["Region"].astype(str))
    else:
        df = long[long["Region"] == region]
        if df.empty:
            return pd.DataFrame()
        key = df["Model"].astype(str) + "|" + df["Scenario"].astype(str)
    df = df.assign(key=key)
    wide = df.pivot_table(index="key", columns=["Variable", "Year"],
                          values="Value", aggfunc="first")
    wide.columns = [f"{v}@{y}" for v, y in wide.columns]
    return wide


def _align(pred_w: pd.DataFrame, gt_w: pd.DataFrame, years=None, min_col_coverage=0.9):
    """
    Keep columns present in both inputs, then keep only columns populated in at
    least min_col_coverage of scenarios in BOTH, then drop incomplete scenarios.

    Pruning columns before rows matters: in real IAMC files no single
    (variable, year) column is complete, so dropping incomplete scenarios first
    removes every scenario. Pruning sparse columns first recovers the dense
    core of the data, typically the decadal years.

    Returns (pred, gt, variables, years, n_cols_dropped, n_rows_dropped).
    """
    cols = sorted(set(pred_w.columns) & set(gt_w.columns))
    if years:
        keep_y = {str(y) for y in years}
        cols = [c for c in cols if c.rsplit("@", 1)[1] in keep_y]
    kept = [c for c in cols
            if pred_w[c].notna().mean() >= min_col_coverage
            and gt_w[c].notna().mean() >= min_col_coverage]
    before_rows = len(pred_w) + len(gt_w)
    pred_w, gt_w = pred_w[kept].dropna(), gt_w[kept].dropna()
    variables = sorted({c.rsplit("@", 1)[0] for c in kept})
    yrs       = sorted({c.rsplit("@", 1)[1] for c in kept})
    return (pred_w, gt_w, variables, yrs,
            len(cols) - len(kept), before_rows - (len(pred_w) + len(gt_w)))


def _own_scale(pred_w, gt_w, variables, years):
    """
    Variable -> its own typical value: the median absolute value over NON-ZERO
    entries, pooled across both classes so the yardstick is identical for both.

    Non-zero entries matter. A technology absent in most countries is zero most
    of the time, so its plain median is zero and no threshold would apply — yet
    those are precisely the variables where exact-zero versus tiny-positive is
    the giveaway. The median when present gives the right scale.
    """
    out = {}
    for v in variables:
        cols = [f"{v}@{y}" for y in years if f"{v}@{y}" in pred_w.columns]
        if not cols:
            continue
        pooled = np.abs(np.r_[pred_w[cols].values.ravel(), gt_w[cols].values.ravel()])
        nz = pooled[(pooled > 0) & np.isfinite(pooled)]
        med = float(np.median(nz)) if nz.size else 0.0
        if med > 0:
            out[v] = med
    return out


def _yardsticks(pred_w, gt_w, variables, years, denominator=None):
    """
    Variable -> yardstick: a str naming the aggregate to divide by, read per
    (scenario, region, year), or a float for the variable's own scale.

    Order of preference: the explicitly named denominator, then the '|' parent
    where present, then the variable's own scale.
    """
    own     = _own_scale(pred_w, gt_w, variables, years)
    present = set(variables)

    def usable(ref):
        return ref in present and all(f"{ref}@{y}" in pred_w.columns for y in years)

    out = {}
    for v in variables:
        if denominator and v != denominator and usable(denominator):
            out[v] = denominator
        elif "|" in v and usable(v.rsplit("|", 1)[0]):
            out[v] = v.rsplit("|", 1)[0]
        elif v in own:
            out[v] = own[v]
    return out


def _snap(df: pd.DataFrame, tol: float, yard: dict, years: list[str]) -> pd.DataFrame:
    """
    Values below tol x yardstick -> exactly 0.

    A str yardstick names a variable, read per row and year; a float is a fixed
    scale. Denominator columns are left alone.
    """
    if not tol:
        return df
    out = df.copy()
    for v, ref in yard.items():
        for y in years:
            c = f"{v}@{y}"
            if c not in out.columns:
                continue
            if isinstance(ref, str):
                rc = f"{ref}@{y}"
                if rc not in df.columns:
                    continue
                denom = df[rc].abs()
            else:
                denom = ref
            out.loc[df[c].abs() < tol * denom, c] = 0.0
    return out


def _signlog(a: np.ndarray) -> np.ndarray:
    return np.sign(a) * np.log1p(np.abs(a))


def _make_xy(pred_w, gt_w, seed):
    """
    F, lab, groups. Emulator is class 1.

    If the two frames share scenario keys the emulator is a reconstruction type:
    keep matched keys and put each pair in one CV fold, otherwise a prediction
    trains against its own reference row and the score is inflated. Unpaired
    (generative) output is balanced by subsampling instead.
    """
    shared = pred_w.index.intersection(gt_w.index)
    if len(shared) >= 0.5 * min(len(pred_w), len(gt_w)):
        e, r = pred_w.loc[shared], gt_w.loc[shared]
        groups, paired = np.r_[np.arange(len(shared)), np.arange(len(shared))], True
    else:
        n = min(len(pred_w), len(gt_w))
        e = pred_w.sample(n, random_state=seed)
        r = gt_w.sample(n, random_state=seed)
        groups, paired = np.arange(2 * n), False
    F   = _signlog(np.vstack([e.values, r.values]))
    lab = np.r_[np.ones(len(e), int), np.zeros(len(r), int)]
    return F, lab, groups, paired


def _score(F, lab, groups, seed):
    """Out-of-fold P(emulator) -> (AUC, pMSE)."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import GroupKFold
    from sklearn.metrics import roc_auc_score

    p = np.zeros(len(lab), float)
    for tr, te in GroupKFold(N_FOLDS).split(F, lab, groups):
        m = HistGradientBoostingClassifier(
            max_depth=4, max_iter=200, learning_rate=0.1, random_state=seed
        ).fit(F[tr], lab[tr])
        p[te] = m.predict_proba(F[te])[:, 1]
    c = lab.mean()
    return roc_auc_score(lab, p), float(np.mean((p - c) ** 2))


def run(
    predictions: pd.DataFrame,
    ground_truth: Optional[pd.DataFrame] = None,
    out_dir: str = "results",
    run_id: str = "run",
    region: str = "World",
    years: Optional[list] = None,
    min_col_coverage: float = 0.9,
    n_scenarios: Optional[int] = None,
    snap_denominator: Optional[str] = None,
    snap_thresholds: Optional[list] = None,
    snap_headline: float = SNAP_HEADLINE,
    pass_auc: float = PASS_AUC,
    n_repeats: int = N_REPEATS,
    min_scenarios: int = MIN_SCENARIOS,
    **kwargs,
) -> dict:
    """
    Run source discrimination on pre-loaded, pre-normalised DataFrames.

    Returns dict with keys: check_name, passed, results, summary,
    unit_warnings, skipped.
        results — one row per (snap threshold, seed)
        summary — mean AUC and pMSE per snap threshold
    """
    check_name = "propensity_score"
    empty = pd.DataFrame()

    def skip(msg):
        print(f"  [{check_name}] {msg}")
        return {"check_name": check_name, "passed": True, "results": empty,
                "summary": empty, "unit_warnings": [], "skipped": [msg]}

    if ground_truth is None:
        return skip("No ground truth provided — skipping.")
    try:
        import sklearn  # noqa: F401
    except ImportError:
        return skip("scikit-learn not installed — skipping. Add it with: poetry add scikit-learn")

    thresholds = SNAP_THRESHOLDS if snap_thresholds is None else [float(t) for t in snap_thresholds]
    if snap_headline not in thresholds:
        thresholds = sorted(set(thresholds) | {snap_headline})

    pred_w, gt_w = _wide(predictions, region), _wide(ground_truth, region)
    if pred_w.empty or gt_w.empty:
        return skip(f"No rows for region '{region}' in one or both inputs — skipping.")

    pred_w, gt_w, variables, yrs, n_cols_dropped, n_rows_dropped = _align(
        pred_w, gt_w, years, min_col_coverage)
    if min(len(pred_w), len(gt_w)) < min_scenarios:
        return skip(f"Only {len(pred_w)} predicted and {len(gt_w)} reference complete "
                    f"scenarios after aligning on {len(variables)} shared variables "
                    f"(need {min_scenarios}) — skipping.")

    if n_scenarios:
        # Cap both classes at the same count so the score is comparable across
        # datasets. AUC rises with n -- a bigger evaluation set gives the
        # classifier more to learn from -- so raw scores from different n
        # conflate emulator quality with how much data happened to be available.
        shared = pred_w.index.intersection(gt_w.index)
        if len(shared) >= 0.5 * min(len(pred_w), len(gt_w)):
            keep   = shared[:n_scenarios]
            pred_w, gt_w = pred_w.loc[keep], gt_w.loc[keep]
        else:
            pred_w = pred_w.sample(min(n_scenarios, len(pred_w)), random_state=0)
            gt_w   = gt_w.sample(min(n_scenarios, len(gt_w)), random_state=0)
        print(f"  [{check_name}] Capped at {len(pred_w):,} scenarios per class "
              f"(--n_scenarios {n_scenarios}).")

    yard      = _yardsticks(pred_w, gt_w, variables, yrs, snap_denominator)
    unsnapped = [v for v in variables if v not in yard]
    _, _, _, paired = _make_xy(pred_w, gt_w, 0)

    print(f"  [{check_name}] {len(pred_w):,} predicted and {len(gt_w):,} reference "
          f"scenarios, region '{region}'.")
    print(f"  [{check_name}] {len(variables)} variables x {len(yrs)} years "
          f"= {pred_w.shape[1]} features; "
          f"{n_cols_dropped:,} sparse columns and {n_rows_dropped:,} incomplete "
          f"scenarios dropped (column coverage >= {min_col_coverage:g}).")
    print(f"  [{check_name}] Years kept: {', '.join(yrs)}")
    print(f"  [{check_name}] {'Paired' if paired else 'Unpaired'} — CV grouped by "
          f"{'scenario pair' if paired else 'row'}.")
    print(f"  [{check_name}] Snapping {len(yard)} of {len(variables)} variables "
          f"; {len(unsnapped)} not snapped.")
    n_agg = sum(isinstance(r, str) for r in yard.values())
    print(f"  [{check_name}] {n_agg} normalised by a system aggregate, "
          f"{len(yard) - n_agg} by their own scale (conservative fallback).")
    if unsnapped:
        print(f"  [{check_name}] Not snapped: {', '.join(unsnapped)}")

    rows = []
    for tol in thresholds:
        p_s, g_s = _snap(pred_w, tol, yard, yrs), _snap(gt_w, tol, yard, yrs)
        for seed in range(n_repeats):
            F, lab, groups, _ = _make_xy(p_s, g_s, seed)
            auc, pmse = _score(F, lab, groups, seed)
            rows.append(dict(snap_threshold=tol, seed=seed, auc=auc, pmse=pmse))

    results = pd.DataFrame(rows)
    summary = (results.groupby("snap_threshold")
                      .agg(auc_mean=("auc", "mean"), auc_std=("auc", "std"),
                           pmse_mean=("pmse", "mean"), pmse_std=("pmse", "std"))
                      .reset_index())

    head = summary.loc[summary.snap_threshold == snap_headline].iloc[0]
    raw  = summary.loc[summary.snap_threshold == summary.snap_threshold.min()].iloc[0]

    for _, r in summary.iterrows():
        print(f"  [{check_name}] snap {r.snap_threshold:<8.4g} "
              f"AUC {r.auc_mean:.4f}  pMSE {r.pmse_mean:.4f}")
    print(f"  [{check_name}] Gap from raw to headline: "
          f"{raw.auc_mean - head.auc_mean:+.4f} AUC — a large gap means the "
          f"detectability is concentrated in near-zero representation.")

    # NOTE: the criterion is INVERTED relative to every other check in the suite.
    # A faithful emulator makes the classifier fail, so a LOW score passes.
    passed = bool(head.auc_mean <= pass_auc)
    print(f"  [{check_name}] AUC {head.auc_mean:.4f} at snap {snap_headline:g} "
          f"vs pass threshold {pass_auc} (lower is better) -> "
          f"{'PASS' if passed else 'FAIL'}")

    out_path = make_out_dir(out_dir, run_id, check_name)
    save_check_outputs(out_path, results, summary,
                       skipped=[f"Not snapped: {v}" for v in unsnapped])

    return {
        "check_name":    check_name,
        "passed":        passed,
        "results":       results,
        "summary":       summary,
        "unit_warnings": [],
        "skipped":       unsnapped,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Propensity score (pMSE) — can a classifier separate emulator "
                    "output from its reference set? Lower is better."
    )
    parser.add_argument("--predictions",  required=True, help="Predictions CSV (IAMC format)")
    parser.add_argument("--ground_truth", required=True, help="Reference CSV (IAMC format)")
    parser.add_argument("--run_id",       required=True, help="Run identifier")
    parser.add_argument("--out_dir",      default="results", help="Output directory")
    parser.add_argument("--region",       default="World",
                        help="Region to compare (default World), or 'all' to keep every "
                             "region and fold it into the scenario key")
    parser.add_argument("--years", nargs="+", type=int, default=None,
                        help="Years to use (default: all shared)")
    parser.add_argument("--min_col_coverage", type=float, default=0.9,
                        help="Keep only (variable, year) columns populated in at least "
                             "this share of scenarios in both inputs (default 0.9)")
    parser.add_argument("--snap_denominator", default=None,
                        help="Aggregate to normalise by where it is not the '|' parent, "
                             "e.g. 'Final Energy|Electricity' for dispatch output")
    parser.add_argument("--n_scenarios", type=int, default=None,
                        help="Cap scenarios per class, so scores from datasets of "
                             "different size are comparable (default: use all)")
    parser.add_argument("--snap_thresholds", nargs="+", type=float, default=None,
                        help=f"Snap thresholds as a share of the yardstick "
                             f"(default {SNAP_THRESHOLDS})")
    parser.add_argument("--snap_headline", type=float, default=SNAP_HEADLINE,
                        help=f"Threshold the pass/fail decision uses (default {SNAP_HEADLINE})")
    parser.add_argument("--pass_auc", type=float, default=PASS_AUC,
                        help=f"Pass if mean AUC at the headline threshold is at or below "
                             f"this (default {PASS_AUC}); lower is better")
    parser.add_argument("--n_repeats", type=int, default=N_REPEATS,
                        help=f"Repeats per threshold (default {N_REPEATS})")
    parser.add_argument("--min_scenarios", type=int, default=MIN_SCENARIOS,
                        help=f"Minimum complete scenarios per class (default {MIN_SCENARIOS})")

    args = parser.parse_args()

    pred = normalize_to_canonical(load_csv(args.predictions))
    gt   = normalize_to_canonical(load_csv(args.ground_truth))

    result = run(predictions=pred, ground_truth=gt, out_dir=args.out_dir,
                 run_id=args.run_id, region=args.region, years=args.years,
                 min_col_coverage=args.min_col_coverage,
                 n_scenarios=args.n_scenarios,
                 snap_denominator=args.snap_denominator,
                 snap_thresholds=args.snap_thresholds, snap_headline=args.snap_headline,
                 pass_auc=args.pass_auc, n_repeats=args.n_repeats,
                 min_scenarios=args.min_scenarios)

    print(f"\nPropensity score: {'PASSED' if result['passed'] else 'FAILED'}")
    print(f"Results saved to {args.out_dir}/{args.run_id}/propensity_score/")


if __name__ == "__main__":
    main()
