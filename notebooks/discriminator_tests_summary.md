# Discriminator tests: can a classifier tell generated/emulated output from the reference?

Summary of the notebooks in this folder. Idea: train a classifier to tell sources apart. AUC 0.5 means indistinguishable; 1.0 means trivially separable.

## 1. Where it fits in the framework

- **Main home:** output level x statistical fidelity. It is a multivariate two-sample test of the joint distribution, complementing per-variable tests (KS, variance fidelity).
- **Diagnostic link:** feature importance and per-tech statistics connect it to output level x domain plausibility (negative values, energy balance, missing corner solutions).
- **Not a sensitivity (III) test.**
- Not checked against the full outline doc; confirm the placement against your quadrant definitions.

## 2. Li (Deep-IAM) vs Shin (ML-IAM) vs AR6

**Notebooks:** `source_discrimination.ipynb` (clustering, no training), `source_discrimination_classifier.ipynb` (classifier).

**Setup**
- 13 variables shared by all three sources: Primary Energy Coal/Gas/Oil, Secondary Energy|Electricity, and Electricity by Biomass, Coal, Gas, Geothermal, Hydro, Nuclear, Oil, Solar, Wind.
- World only, decadal 2020-2100 (117 features).
- 86 scenarios per source (Shin has only 86 complete World scenarios).
- AR6 scenarios that also appear in Shin were removed (68), so none sit in two classes.

**Two bugs found and fixed in the notebooks** (the source files are not patched yet)
1. **Shin units.** All Shin energy variables are stored in PJ/yr, though the config labels Secondary Energy as EJ. Divided by 1000. Without this the sources are trivially separable.
2. **Li variable labels scrambled.** `FEATURE_NAMES` in `em-iam-val/adapters/li_adapter.py` (and the authors' `generate_vae_pretrained.py`) does not match the order used in `VAE-Secondary.ipynb`, which the saved weights and `gen_data_vae.npy` follow. For example, the column labelled Geothermal is total Electricity. Electricity sum-check error: about 722% with the adapter's order, about 2% with the notebook order. This explains the 2019.9% sum-check error in the report.

**Clustering (k=3, no classifier)**

After the fixes, clustering finds no source structure: ARI 0.005 for 3 clusters (shuffled labels give 0.0). The pairs are Li vs AR6 ARI 0.05, Li vs Shin 0.02, AR6 vs Shin -0.003. Clustering only sees the dominant structure (probably policy ambition), so this is a weak test.

**Classifier (gradient boosting, 5-fold CV, 10 balanced subsamples)**

| | Accuracy | AUC |
|---|---|---|
| 3-class (chance 0.33) | 0.88 | 0.97 |
| Li vs AR6 | 0.92 | 0.97 |
| Li vs Shin | 0.91 | 0.96 |
| AR6 vs Shin | 0.93 | 0.98 |

Logistic regression is much weaker (3-class AUC 0.71). Shuffled labels give AUC 0.51.

**What it uses**
- Top feature: Electricity|Oil (permutation importance 0.25, about twice the next), then Wind (0.12), Biomass, Solar, Gas.
- Electricity|Oil is a numerical tell: AR6 has exact zeros in 16% of entries, Shin has negative values in 24%, Li has neither. About 77% of values in all three sources are below 1% of total electricity.

**Does ignoring near-zeros fix it?** (values below a share of a yardstick set to exactly 0; yardstick is total electricity for sources, fossil primary energy for PE)

![Scenario AUCs](figures/fig1_scenarios_auc.png)

| Pair | Raw | Elec\|Oil only, 1% | All variables, all three sources, 1% | Li+Shin only, 1% |
|---|---|---|---|---|
| Li vs AR6 | 0.972 | 0.888 | 0.888 | **0.990** |
| Li vs Shin | 0.964 | 0.930 | 0.930 | 0.930 |
| AR6 vs Shin | 0.982 | 0.893 | 0.892 | **0.997** |

- Snapping helps modestly (AUC 0.89-0.93) but stalls well above 0.5. Dropping Electricity|Oil entirely gives the same result, so Oil accounts for about 0.05-0.09 of AUC and the rest is real structure.
- **Snapping only Li and Shin makes it worse.** AR6 keeps its tiny non-zero values, so exact zeros become a new tell. Any treatment must be applied identically to every source.
- After snapping all three at 1%, the 3-class accuracy is 0.76 (AUC 0.90). Wind is the largest remaining tell (importance 0.17), then Nuclear, Solar and Coal at about 0.04. Not yet diagnosed.

## 3. Multi-country dispatch emulators vs the LP simulator

**Notebooks:** `ensemble_emulator_vs_lp_discriminator.ipynb` (4 base checkpoints), `ensemble_sinkhorn_vs_lp_discriminator.ipynb` (best model).
**Pair files:** `adapted-data/proto_iam_ensemble_pairs.npz`, `proto_iam_sinkhorn_pairs.npz`, made by `dump_ensemble_pairs.py` and `dump_ensemble_pairs_sinkhorn.py`.

**Setup**
- Real = LP activity, fake = emulator activity on the same held-out inputs, 17 techs.
- Features: y only (shares of demand), and inputs + y.
- CV keeps both members of a pair in the same fold; a leave-countries-out variant gives the same result within 0.01.
- Best model = Sinkhorn balancing, K=128, 6,000 epochs (`sigmoid_price_sinkhorn_best.pt`, run 20260710_unknown_sinkhorn_sweep; 129 countries, 13,640 held-out rows). Country-pool hash and dataset fingerprint match the run's recorded values.
- The 4 base checkpoints use 14,640 held-out rows across 147 countries, rebuilt from cached files because the IIASA country-data drive was not mounted; the split may not match training exactly.

![Emulator AUCs](figures/fig2_emulator_auc.png)

| Emulator | AUC y only | AUC inputs + y | Accuracy |
|---|---|---|---|
| bisect_price (and +rent, identical) | 0.80 | 0.85 | 0.75 |
| sigmoid_price (and +rent) | 0.99 | 0.998 | 0.98 |
| **Sinkhorn K=128, 6000 ep** | 0.995 | 0.997 | 0.96 |

Shuffled labels give AUC 0.50. The ranking is the opposite of the R^2 ranking: the test tracks structure, not pointwise fit.

**What each emulator gets wrong**

![Dispatch structure](figures/fig3_dispatch_structure.png)

- An LP dispatch is a corner solution: techs are either off (46%) or at capacity (46%), and only the marginal tech is in between (8%).
- **Sigmoid (plain)** puts 78% of techs in between, uses import in 87% of rows (LP 20%), and has a heavy-tailed energy-balance error (median 6%, 95th percentile about 23x).
- **Bisect** copies the corner structure closely and has exact balance. Its error sits on the marginal tech (14% of demand where the LP tech is in between, versus 3% at zero and 2% at capacity), plus extra marginal activity and import use (29% of rows vs 20%). This is an inference from where the errors fall, not a checked mechanism.
- **Sinkhorn** is close to the LP on structure (41% zero, 43% at capacity, 16% in between), with median balance error 0 and 95th percentile 2.4%. Its marginal-tech error is 4.5% of demand (vs 0.7% at zero, 0.2% at capacity). Import is used in 27.5% of rows vs 20.7%.

**Most of Sinkhorn's detectability is numerical, not economic**
- The Sinkhorn model never outputs an exact zero: 0.2% of available tech-slots vs 45% for the LP; import is exactly 0 in 0.4% of rows vs 79%.
- Import is the top tell (importance 0.34, next 0.02).

![Snapping curve](figures/fig4_snap_curve.png)

When values below a share of demand are snapped to exactly 0 (LP and emulator both), Sinkhorn's AUC falls 0.997 -> 0.929 -> 0.808 -> 0.589 (thresholds 0.01%, 0.1%, 1%). Bisect barely moves (0.854 -> 0.807), so its tell is real. Plain sigmoid was not tested with snapping, so its tell may also be partly numerical.

**Recommendation for the paper:** report AUC at a snapping threshold of 0.1-1% of demand alongside the raw value.

## 4. Fixes applied and open items

**Done**
- `adapters/li_adapter.py`: `FEATURE_NAMES` now matches the VAE training order.
- `adapted-data/li_vae_01_*.csv` regenerated with the fixed adapter (old versions kept in `adapted-data/_old_li_labels/`).
- Both Li/Shin/AR6 notebooks no longer relabel Li themselves; re-run, results unchanged.
- Li validation report re-run: hierarchy sum-check mean relative error is now **2.7%** (was 2019.9%). `reports/li_vae_01/report.md` and the per-check `summary.csv` files are updated.
- `make_val_report.py`: fixed a crash when a bounds check has zero violations (`Violation_Type` was all-NaN).

**Open**
- `generate_vae_pretrained.py` (authors' code in `Li-emulation`) still has the old order; not touched.
- The large per-row `results.csv` files for `li_vae_01` (about 1.2 GB) were not copied back, so `results/li_vae_01/*/results.csv` is stale or missing for the rerun checks; re-run `validate.py` on a machine with more memory (this laptop VM ran out at the derived-bounds check) if you need them.
- Li sum-check pass rate is still low (14% vs 59% for AR6 ground truth) and derived-bounds check fails (52k violations); not investigated.
- Diagnose the remaining Wind tell in the Li/Shin/AR6 test.
- Check the bisect marginal-tech explanation on rows near rank-swap points.
- Re-run the base-checkpoint emulator tests with snapping.
