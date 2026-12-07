# em-iam-val: a validation suite for ML emulators of integrated assessment models

A study-agnostic validation suite for machine learning emulators of integrated
assessment models (IAMs). It is the applied companion to a validation framework
that organises candidate validation methods along two axes, and it implements a
small, deliberately chosen set of headline checks drawn from that framework.

The suite works with any emulator whose outputs can be expressed in
[IAMC timeseries format](https://docs.ece.iiasa.ac.at/iamc.html).

---

## The framework

Validation methods are organised by the **target** of validation (what kind of
thing is being tested) and the **level** of validation (which aspect of the
output is being interrogated).

|  | Statistical fidelity | Domain plausibility |
|---|---|---|
| **Output** — individually assessed variables | **I** | **II** |
| **Justification** — relational structure and internal coherence | **III** | **IV** |

The level distinguishes answers that are *right* (output) from answers that are
right *for the right reasons* (justification).

A complete validation runs at least one check from every quadrant. Statistical
accuracy alone is insufficient: an emulator can reach a high R² and still
produce outputs that could not have come from any real IAM run.

---

## The checks

Each quadrant carries two checks. Quadrants I and III carry one check that
applies to any emulator and one that requires a 1:1 correspondence between
predicted and reference scenarios. Quadrants II and IV are emulator-agnostic
throughout: a domain-plausibility test does not depend on how a scenario was
produced.

| Quadrant | Check | Applies to | Status |
|---|---|---|---|
| I | Propensity score (pMSE) | any emulator | **implemented** |
| I | Per-scenario error metrics — nRMSE, nMAE, R², bias | reconstruction | **implemented** |
| II | Physical bounds | any emulator | **implemented** |
| II | Ensemble envelope check | any emulator | planned |
| III | HSIC indices | any emulator | planned |
| III | Johnson indices | reconstruction | planned |
| IV | Variable hierarchy sum check | any emulator | **implemented** |
| IV | Derived MAC curve monotonicity | any emulator | planned |

### Implemented

**`common.physical_bounds_check`** — Quadrant II. Checks predictions against
hard physical lower bounds that must hold by definition regardless of scenario,
such as energy generation being non-negative. Requires no ground truth.

**`common.propensity_score`** — Quadrant I. Trains a classifier to separate emulator
output from its reference set. If the emulator is faithful, the classifier cannot beat
chance. Reports AUC and pMSE = mean((p̂ − c)²), both out-of-fold.

**Lower is better** — AUC 0.5 means indistinguishable, 1.0 trivially separable. This is
the only check whose criterion runs this way round.

Three things it does that are easy to get wrong by hand:

- **Snapping.** A simulator with corner solutions returns exact zeros; a smooth emulator
  never does, and a classifier wins on that alone. Values below a threshold share of
  their *parent* variable are zeroed in **both** classes, and the check sweeps a range of
  thresholds. Snap both classes or neither — treating one side leaves the other side's
  small non-zeros as a new tell. The gap between the raw and headline score says whether
  detectability is concentrated in near-zero representation or spread through the output.
- **Column pruning before row dropping.** In real IAMC files no (variable, year) column is
  complete, so dropping incomplete scenarios first removes every scenario. Sparse columns
  go first, which recovers the dense core — usually the decadal years.
- **Grouped CV.** Where predictions and reference share scenario keys the emulator is a
  reconstruction type, so each pair is kept in one fold. Otherwise a prediction trains
  against its own reference row and the score is inflated. Unpaired output is balanced by
  subsampling instead.

Key options: `--snap_thresholds` (default `0 0.0001 0.001 0.01`), `--snap_headline`
(default 0.001), `--pass_auc` (default 0.60), `--min_col_coverage` (default 0.9),
`--region` (default World), `--years`, `--n_repeats`, `--min_scenarios`

**`common.sum_check`** — Quadrant IV. Auto-discovers parent–child variable
relationships from the `|` separator convention and verifies that each predicted
parent equals the sum of its direct children at every timestep:

```
error = |parent − Σ children| / |parent|
```

A scenario passes if its mean relative error falls below the threshold
(default 1.2%). Emulators are often expected to fail this check — the failure
rate is the signal.

Key options: `--threshold`, `--abs_floor`, `--pass_mode` (mean|all)

**`reconstruction.error_metrics`** — Quadrant I. Normalised RMSE, normalised
MAE, R² and normalised bias between predictions and held-out IAM scenarios, all
normalised by the mean absolute ground truth value per variable–region pair so
they are dimensionless and comparable across variables. Broken down by
variable–region, by variable, and by variable–year, with an nRMSE portrait
matrix.

R² is computed *within* each (Variable, Region) pair. Pooled R² across all
variables, regions and timepoints simultaneously inflates the score by capturing
trivial between-variable and between-region variance.

---

## Design

The suite has a strict two-layer architecture.

**Adapters** convert study-specific artifacts into IAMC-format CSVs. They know
about model checkpoints, numpy arrays and unit conventions. They produce data
and nothing else.

**Checks** consume IAMC-format CSVs and have no knowledge of where the data came
from. Each exposes `run(predictions, ground_truth, ...)` taking DataFrames, plus
a standalone CLI that reads files directly. Checks never import adapters, never
load model objects, and never reach into a training repository. **The IAMC
convention is the suite's only data interface.**

Any emulation study can be validated by writing one adapter, or by passing a
standard IAMC file directly with no adapter at all.

### Canonical units

`load_csv()` accepts IAMC wide format directly. Units are read per row and
converted once, before any check runs.

| Dimension | Canonical unit |
|---|---|
| Energy | EJ |
| CO₂ | MtCO₂ |
| CH₄ | MtCH₄ |
| N₂O | MtN₂O |
| CO₂eq (Kyoto aggregates) | MtCO₂eq (not converted) |

---

## Repository structure

```
em-iam-val/
├── validate.py                 # Unified runner; check registry by quadrant
├── checks/
│   ├── utils.py                # IAMC loading, unit normalisation, shared helpers
│   ├── common/                 # Checks applicable to any emulator
│   ├── reconstruction/         # Checks needing 1:1 predicted/reference pairing
│   └── generation/             # Reserved; currently empty by design
├── adapters/
│   ├── shin_adapter.py         # Shin et al. 2026, reconstruction emulator
│   ├── li_adapter.py           # Li et al. 2025, generative emulator
│   └── gcamnet_adapter.py      # GCAMnet, not assessed in the paper
├── notebooks/                  # Exploratory work; pMSE prototype
├── adapted-data/               # IAMC CSVs written by adapters (gitignored)
└── results/                    # Check outputs per run_id (gitignored)
```

`checks/generation/` is empty deliberately. Every test applicable to generative
emulators turned out to be emulator-agnostic, so it lives in `common/`.

---

## Installation

```bash
cd em-iam-val
poetry install
poetry shell
```

`propensity_score` needs scikit-learn, which is in `pyproject.toml`. If it is missing
the check skips with a message rather than failing the run.

## Usage

```bash
# Reconstruction emulator
python validate.py \
    --predictions adapted-data/shin_01_predictions.csv \
    --ground_truth adapted-data/shin_01_ground_truth.csv \
    --run_id shin_01 \
    --method_type reconstruction

# Generative emulator
python validate.py \
    --predictions adapted-data/li_vae_01_predictions.csv \
    --ground_truth adapted-data/li_vae_01_ground_truth.csv \
    --run_id li_vae_01 \
    --method_type generation

# Emulator-agnostic checks only
python validate.py --predictions my_scenarios.csv --run_id my_run
```

Results are written to `results/<run_id>/<check_name>/`.

| Flag | Default | Description |
|---|---|---|
| `--method_type` | none | `reconstruction` or `generation`; adds type-specific checks |
| `--only` | all | Run only these checks |
| `--skip` | none | Skip these checks |
| `--percentile` | 1.0 | Tail percentile for empirical bounds |
| `--threshold` | 0.012 | Relative error tolerance for the sum check |
| `--world_region` | World | Region label for the global aggregate |

Each check also runs standalone:

```bash
python checks/common/sum_check.py \
    --predictions adapted-data/shin_01_predictions.csv \
    --run_id shin_01
```

---

## Adding a check

1. Create the file in `checks/common/`, `checks/reconstruction/` or
   `checks/generation/`, depending on which emulators it applies to. The
   signature must be:

   ```python
   def run(predictions: pd.DataFrame, ground_truth: pd.DataFrame = None,
           out_dir: str = "results", run_id: str = "run", **kwargs) -> dict:
   ```

   Returning keys `check_name`, `passed`, `results`, `summary`,
   `unit_warnings`, `skipped`.

2. Add a `main()` with argparse that calls
   `normalize_to_canonical(load_csv(...))` before `run()`.

3. Register it in the corresponding list in `validate.py`, **under the quadrant
   it tests**. State the quadrant in the module docstring and say why.

## Adding an adapter

Write `adapters/<study>_adapter.py` that loads whatever format the study uses,
builds a long-format DataFrame with columns `Model, Scenario, Region, Year,
Variable, Value, Units`, then calls `long_to_iamc()` from `checks/utils.py`
before writing to CSV. Unit conversion happens at load time.

---

## License

MIT. See [LICENSE](LICENSE).

AR6 scenario data used by the checks carries its own licence and must be
obtained and used in compliance with the
[IIASA AR6 license](https://data.ene.iiasa.ac.at/ar6/#/license).
