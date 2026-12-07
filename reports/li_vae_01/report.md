# Li VAE validation

**Run ID:** `li_vae_01`
**Generated:** 2026-10-09 13:07
**Results:** `results/li_vae_01/`

---

## Overview

**1. Hierarchy Sum Check**

| Metric | Predictions | Ground Truth |
| --- | --- | --- |
| Pass rate | 14.1% | 58.9% |
| Mean relative error | 2.698% | 10.095% |

**2. Growth Rate Plausibility**

| Metric | Predictions | Ground Truth |
| --- | --- | --- |
| Pass rate (timesteps) | 98.5% | 98.0% |

**3. Regional Consistency**

_No complete regional groupings in this dataset._

**4. Physical Bounds Check**

| Metric | Predictions |
| --- | --- |
| Pass rate (timesteps) | 100.0% |

**5. Hard Historical Constraints** _(PASS = within IP range, WARN = within outer tolerance)_

| Sub-check | Pass (%) | Warn (%) | Fail (%) | GT Pass (%) | GT Warn (%) | GT Fail (%) |
| --- | --- | --- | --- | --- | --- | --- |
| ccs_2020 | 96.7% | 3.0% | 0.2% | 98.2% | 1.4% | 0.3% |

**6. Soft Future Constraints**

| Sub-check | Pass (%) | Fail (%) | GT Pass (%) | GT Fail (%) |
| --- | --- | --- | --- | --- |
| ccs_2030 | 95.3% | 4.7% | 91.3% | 8.7% |
| nuclear_electricity_2030 | 97.8% | 2.2% | 94.1% | 5.9% |

**7. SCI Vetting Checks**

| Sub-check | Pass (%) | Warn (%) | Fail (%) | GT Pass (%) | GT Warn (%) | GT Fail (%) |
| --- | --- | --- | --- | --- | --- | --- |
| hist_primary_coal | 97.0% | 0.0% | 3.0% | 97.9% | 0.0% | 2.1% |
| hist_primary_gas | 94.8% | 0.0% | 5.2% | 98.6% | 0.0% | 1.4% |
| hist_primary_oil | 97.5% | 0.0% | 2.5% | 97.3% | 0.0% | 2.7% |
| longterm_ccs_2035 | 92.8% | 7.2% | 0.0% | 87.5% | 12.5% | 0.0% |
| longterm_ccs_2040 | 89.3% | 10.7% | 0.0% | 82.3% | 17.7% | 0.0% |
| nearterm_ccs | 35.0% | 43.7% | 21.3% | 11.6% | 55.6% | 32.8% |

**8. Inter-variable Correlations**

| Metric | Predictions | Ground Truth |
| --- | --- | --- |
| Mean \|Δr²\| vs ground truth | 0.0415 | 0.0000 (reference) |

**9. KS Distributional Test**

| Metric | Value |
| --- | --- |
| Mean D statistic | 0.1397 |
| Variables failing (corrected) | 16 / 16 |

**10. Variance Fidelity**

| Metric | Value |
| --- | --- |
| Median variance ratio | 0.8503 |
| Pass rate (variable-regions) | 93.8% |

---

## 1. Hierarchy Sum Check

_Checks that predicted parent variables equal the sum of their direct children
at every timestep. Predictions are **expected to fail** this check — the failure
rate quantifies how much the model violates IAM accounting identities._

### Pass Rates by Parent Variable

| Parent Variable | Scenario-regions | Pass rate (%) | Mean error (%) | Max error (%) |
| --- | --- | --- | --- | --- |
| Secondary Energy\|Electricity | 30000 | 14.0633 | 2.6981 | 33.3326 |

### Error Distribution

![Sum check error distribution](figures/sum_check_error_dist.png)

### Mean Error by Year

![Sum check error by year](figures/sum_check_error_by_year.png)

### Error Percentile Comparison — Predictions vs Ground Truth

| Percentile | Predictions (%) | Ground truth (%) |
| --- | --- | --- |
| p50 | 2.3036 | 0.8424 |
| p75 | 3.3797 | 1.8139 |
| p90 | 4.7061 | 3.3668 |
| p95 | 5.8137 | 5.8508 |
| p99 | 9.7373 | 11.4583 |

### Example Failure

_The median failing scenario (by mean error) is shown below._

#### Example failure — predictions

**Scenario:** VAE | gen_09944 | World  
**Parent variable:** Secondary Energy|Electricity  
**Mean error:** 2.55%  (median failing scenario)

| Year | Biomass | Coal | Gas | Geothermal | Hydro | Nuclear | Oil | Solar | Wind | Sum of children | Parent value | Error (%) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 | 1.759 | 31.251 | 26.764 | 0.914 | 17.998 | 7.679 | 2.002 | 4.165 | 6.357 | 98.889 | 100.584 | 1.69 | FAIL |
| 2030 | 2.444 | 21.47 | 32.24 | 1.34 | 22.472 | 8.744 | 0.539 | 25.49 | 20.286 | 135.024 | 136.529 | 1.1 | PASS |
| 2040 | 2.067 | 3.843 | 25.785 | 1.196 | 26.671 | 10.921 | 0.047 | 61.686 | 48.472 | 180.688 | 181.749 | 0.58 | PASS |
| 2050 | 2.044 | 0.723 | 11.736 | 1.187 | 29.294 | 12.287 | 0.036 | 100.656 | 85.998 | 243.96 | 251.082 | 2.84 | FAIL |
| 2060 | 1.724 | 0.342 | 7.469 | 1.196 | 30.723 | 12.554 | 0.012 | 152.891 | 118.152 | 325.063 | 330.625 | 1.68 | FAIL |
| 2070 | 1.694 | 0.308 | 8.745 | 1.145 | 31.257 | 13.925 | 0.005 | 200.937 | 145.682 | 403.697 | 417.748 | 3.36 | FAIL |
| 2080 | 1.104 | 0.286 | 7.922 | 1.109 | 31.789 | 14.022 | 0.0 | 252.267 | 156.728 | 465.23 | 477.292 | 2.53 | FAIL |
| 2090 | 1.122 | 0.246 | 7.344 | 1.017 | 32.624 | 13.585 | 0.0 | 293.366 | 161.235 | 510.539 | 537.461 | 5.01 | FAIL |
| 2100 | 1.46 | 0.248 | 7.065 | 1.117 | 31.929 | 14.491 | 0.0 | 337.778 | 178.996 | 573.084 | 598.161 | 4.19 | FAIL |

#### Example failure — ground truth

**Scenario:** REMIND-MAgPIE 2.1-4.2 | EN_NPi2020_1000_COV | World  
**Parent variable:** Secondary Energy|Electricity  
**Mean error:** 2.13%  (median failing scenario)

| Year | Biomass | Coal | Gas | Geothermal | Hydro | Nuclear | Oil | Solar | Wind | Sum of children | Parent value | Error (%) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010 | 1.195 | 30.167 | 18.091 | 0.325 | 12.741 | 9.547 | 3.646 | 0.298 | 2.046 | 78.055 | 78.055 | 0.0 | PASS |
| 2020 | 2.085 | 30.63 | 22.894 | 0.872 | 19.519 | 8.022 | 2.12 | 3.386 | 5.484 | 95.013 | 95.024 | 0.01 | PASS |
| 2030 | 2.811 | 18.38 | 26.784 | 1.319 | 23.104 | 7.132 | 0.523 | 28.017 | 21.927 | 129.996 | 130.736 | 0.57 | PASS |
| 2040 | 2.721 | 0.506 | 18.014 | 1.336 | 25.322 | 7.254 | 0.02 | 58.072 | 57.697 | 170.943 | 174.113 | 1.82 | FAIL |
| 2050 | 2.836 | 0.019 | 9.687 | 1.312 | 26.881 | 6.952 | 0.0 | 85.272 | 97.497 | 230.456 | 236.125 | 2.4 | FAIL |
| 2060 | 3.924 | 0.008 | 7.802 | 1.276 | 28.131 | 6.085 | 0.0 | 114.508 | 131.631 | 293.366 | 301.445 | 2.68 | FAIL |
| 2070 | 5.423 | 0.013 | 8.919 | 1.252 | 29.082 | 5.281 | 0.0 | 147.842 | 159.81 | 357.622 | 368.555 | 2.97 | FAIL |
| 2080 | 6.729 | 0.025 | 9.78 | 1.233 | 29.834 | 4.884 | 0.0 | 180.22 | 177.243 | 409.948 | 423.964 | 3.31 | FAIL |
| 2090 | 7.568 | 0.032 | 9.855 | 1.183 | 30.648 | 5.882 | 0.0 | 205.703 | 192.284 | 453.154 | 470.327 | 3.65 | FAIL |
| 2100 | 8.195 | 0.03 | 9.835 | 1.23 | 31.316 | 8.621 | 0.0 | 232.592 | 207.765 | 499.583 | 519.97 | 3.92 | FAIL |

---

## 2. Growth Rate Plausibility

_For each predicted trajectory, checks that period-on-period growth rates
fall within empirically-derived bounds from the ground truth data._

**Total timesteps evaluated:** 3,485,808  
**Violations:** 52,483 (1.51%)  

**Ground truth — violation rate:** 1.99%  
_(-0.48pp difference: predictions vs ground truth)_

### Violation Rate by Variable

![Plausibility violations by variable](figures/plausibility_violations_by_variable.png)

### Example Violation

_The most extreme growth rate violation is shown below._

#### Example violation — predictions

**Most extreme growth rate violation**

| Variable | Scenario | Region | Year (from) | Year (to) | Growth rate |
| --- | --- | --- | --- | --- | --- |
| Emissions\|Kyoto Gases | gen_13214 | World | 2090 | 2100 | -2974.3899 |

#### Example violation — ground truth

**Most extreme growth rate violation**

| Variable | Scenario | Region | Year (from) | Year (to) | Growth rate |
| --- | --- | --- | --- | --- | --- |
| Carbon Sequestration\|CCS | R2p1_SSP5-PkBudg900 | World | 2020 | 2030 | +1083.6932 |

---

## 3. Regional Consistency

_Checks that predicted World values equal the sum of predicted subregion values
(R5 / R6 / R10 groupings). Only applicable to datasets with regional breakdowns._

_No complete regional groupings found in this dataset. The check requires all subregions in a grouping (R5/R6/R10) to have data for the same scenario-variable-year combinations. This dataset has partial regional coverage only._


---

## 4. Physical Bounds Check

_Checks predictions against hard physical lower bounds (e.g. energy variables ≥ 0).
These are structural/mathematical constraints that must hold by definition,
independent of the ground truth. Belongs to the **structural/mathematical
constraint validation** family._

**Timesteps checked:** 4,320,000  
**Violations:** 0 (0.000%)  
**Fully clean scenario-regions:** 480,000 / 480,000

### Violations by Variable

✓ No violations detected across any variable.

---

## 5. Derived Bounds Check

_Checks predictions against empirical bounds derived from the ground truth IAM
output (1st–99th percentiles per variable). The IAM's own output distribution
encodes domain knowledge about plausible values. Belongs to the **historical
and domain knowledge comparison** family._

**Timesteps checked:** 4,320,000  
**Violations:** 52,122 (1.207%)  
**Fully clean scenario-regions:** 456,225 / 480,000

### Violations by Variable

![Derived bounds violations by variable](figures/derived_bounds_violations_by_variable.png)

### Example Violation

_The most extreme derived bounds violation is shown below._

#### Example violation — predictions

**Most extreme bounds violation**

| Variable | Scenario | Region | Year | Value | Units | Violation type |
| --- | --- | --- | --- | --- | --- | --- |
| Emissions\|Kyoto Gases | gen_20075 | World | 2090 | 154553.6562 | MtCO2eq/yr | Above derived upper bound (1e+05) |

---

## 6. Hard Historical Constraints

_Checks World-level predictions at 2020 against AR6 vetting reference values
(Nicholls et al. 2022, Table 11). PASS = within IP range, WARN = within outer
tolerance, FAIL = outside outer tolerance. Belongs to the **historical and
domain knowledge comparison** validation family._

| Sub-check | N | Pass (%) | Warn (%) | Fail (%) | GT Pass (%) | GT Fail (%) |
| --- | --- | --- | --- | --- | --- | --- |
| ccs_2020 | 30000 | 96.7000 | 3.0000 | 0.2000 | 99.7000 | 0.3000 |


_Skipped sub-checks (required variables absent): co2_eip_2020: ['Emissions|CO2'], ch4_2020: ['Emissions|CH4'], co2_change_2010_2020: ['Emissions|CO2'], primary_energy_2020: ['Primary Energy'], nuclear_energy_2020: ['Primary Energy|Nuclear'], solar_wind_2020: ['Primary Energy|Solar', 'Primary Energy|Wind']_


---

## 7. Soft Future Constraints

_Checks World-level predictions at 2030–2040 against domain-knowledge
plausibility bounds from the AR6 vetting process (Table 11). Belongs to the
**historical and domain knowledge comparison** validation family._

| Sub-check | N | Pass (%) | Fail (%) | GT Pass (%) | GT Fail (%) |
| --- | --- | --- | --- | --- | --- |
| ccs_2030 | 30000 | 95.4000 | 4.6000 | 91.3000 | 8.7000 |
| nuclear_electricity_2030 | 30000 | 97.8000 | 2.2000 | 94.1000 | 5.9000 |


_Skipped sub-checks (required variables absent): co2_not_negative_2030: ['Emissions|CO2'], ch4_2040: ['Emissions|CH4']_


---

## 8. SCI Vetting Checks

_Scenario vetting criteria from Verpoort et al. (2025), the IAMC's published
successor to the AR6 vetting criteria. Checks CO₂ EIP against CEDS-2025 data
at four anchor years (2010–2025), and CCS feasibility at 2030, 2035, and 2040.
Status: PASS = within medium-concern bounds, WARN = within strong-concern bounds,
FAIL = outside strong-concern (exclusion-level) bounds._

| Sub-check | N | Pass (%) | Warn (%) | Fail (%) | GT Pass (%) | GT Fail (%) |
| --- | --- | --- | --- | --- | --- | --- |
| hist_primary_coal | 120000 | 97.0000 | 0.0000 | 3.0000 | 97.9000 | 2.1000 |
| hist_primary_gas | 120000 | 94.8000 | 0.0000 | 5.2000 | 98.6000 | 1.4000 |
| hist_primary_oil | 120000 | 97.5000 | 0.0000 | 2.5000 | 97.3000 | 2.7000 |
| longterm_ccs_2035 | 30000 | 92.8000 | 7.2000 | 0.0000 | 87.5000 | 0.0000 |
| longterm_ccs_2040 | 30000 | 89.3000 | 10.7000 | 0.0000 | 82.3000 | 0.0000 |
| nearterm_ccs | 30000 | 35.0000 | 43.7000 | 21.3000 | 11.6000 | 32.8000 |


_Not run: hist_co2_eip (['Emissions|CO2'])_


---

## 9. Inter-variable Correlations

_Pearson r² between all variable pairs at years 2030, 2050, and 2100 — comparing
predictions against AR6 ground truth. A well-calibrated emulator should preserve
the correlations present in real IAM data. Methodology follows Li et al. (2025) Fig. 4._

Inter-variable Pearson r² matrices at years 2030, 2050, and 2100, comparing model predictions against AR6 ground truth. Values close to the ground truth indicate the emulator preserves real-world variable relationships. Methodology follows Li et al. (2025) Fig. 4.

### 2030

_Left: predictions. Centre: AR6 ground truth. Right: difference (blue = predictions underestimate correlation, red = overestimate)._

![Inter-variable correlations 2030](figures/correlations_2030.png)

### 2050

_Left: predictions. Centre: AR6 ground truth. Right: difference (blue = predictions underestimate correlation, red = overestimate)._

![Inter-variable correlations 2050](figures/correlations_2050.png)

### 2100

_Left: predictions. Centre: AR6 ground truth. Right: difference (blue = predictions underestimate correlation, red = overestimate)._

![Inter-variable correlations 2100](figures/correlations_2100.png)

### Summary: Mean Absolute Difference in r²

_Average absolute difference between predictions and ground truth correlation matrices (off-diagonal pairs only). Lower is better._

| Year | N variables | Mean \|Δr²\| (off-diagonal) |
| --- | --- | --- |
| 2030.0 | 16.0 | 0.0409 |
| 2050.0 | 16.0 | 0.0412 |
| 2100.0 | 16.0 | 0.0424 |


---

## 10. KS Distributional Test

_Two-sample Kolmogorov-Smirnov test comparing the full distribution of emulator
outputs against IAM ground truth per variable. The D statistic is the maximum
absolute gap between the two empirical CDFs — it captures distributional differences
in shape, skewness, and modality that mean- or variance-level checks miss. p-values
are Bonferroni-corrected across all variables to control the familywise error rate._

**Variables tested:** 16  
**Bonferroni-corrected α:** 0.003125  
**PASS:** 0 &nbsp; **FAIL:** 16  
**Mean D statistic:** 0.1397  
_D < 0.1 = negligible, 0.1–0.3 = small, ≥ 0.3 = large effect._

### Per-variable Results

_Sorted by D statistic descending. p-values are Bonferroni-corrected._

| Variable | D statistic | p (corrected) | Effect size | Status |
| --- | --- | --- | --- | --- |
| Carbon Sequestration\|CCS | 0.2550 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity\|Oil | 0.2327 | 0.0000 | small | FAIL |
| Final Energy\|Liquids | 0.2096 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity\|Gas | 0.1752 | 0.0000 | small | FAIL |
| Primary Energy\|Gas | 0.1744 | 0.0000 | small | FAIL |
| Emissions\|Kyoto Gases | 0.1719 | 0.0000 | small | FAIL |
| Primary Energy\|Coal | 0.1525 | 0.0000 | small | FAIL |
| Primary Energy\|Oil | 0.1268 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity\|Wind | 0.1158 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity | 0.1143 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity\|Solar | 0.1105 | 0.0000 | small | FAIL |
| Secondary Energy\|Electricity\|Hydro | 0.0958 | 0.0000 | negligible | FAIL |
| Secondary Energy\|Electricity\|Coal | 0.0892 | 0.0000 | negligible | FAIL |
| Secondary Energy\|Electricity\|Nuclear | 0.0864 | 0.0000 | negligible | FAIL |
| Secondary Energy\|Electricity\|Geothermal | 0.0706 | 0.0000 | negligible | FAIL |
| Secondary Energy\|Electricity\|Biomass | 0.0538 | 0.0000 | negligible | FAIL |

### D Statistic by Variable

_Green = PASS, red = FAIL (Bonferroni-corrected). D measures the maximum gap between the emulator and IAM CDFs — larger values indicate greater distributional divergence._

![KS statistic by variable](figures/ks_test_by_variable.png)


---

## 11. Variance Fidelity

_Checks whether the emulator reproduces the marginal variance of each output
variable. Inter-variable correlation checks preserve the shape of variable
relationships but normalise out variance — this check catches whether the
emulator is systematically over- or under-dispersed. Variance ratio =
Var(predictions) / Var(ground truth); a well-calibrated emulator should be
close to 1.0. Applicable to both reconstruction and generative runs._

**Variable-region pairs evaluated:** 16  
**Skipped** (near-constant GT): 0  
**PASS:** 15 &nbsp; **WARN:** 1 &nbsp; **FAIL:** 0  
_PASS = variance ratio within 0.5–2.0×; WARN = 0.25–0.5× or 2.0–4.0×; FAIL = outside 4×._

### Per-variable Summary

_Median variance ratio and CV ratio across regions. Values below 1.0 indicate the emulator is under-dispersed; above 1.0 it is over-dispersed._

| Variable | Var Ratio | CV Ratio | Pass Rate | Warn Rate | Fail Rate |
| --- | --- | --- | --- | --- | --- |
| Primary Energy\|Oil | 0.4839 | 0.6685 | 0.0000 | 1.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Oil | 0.7451 | 1.1918 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Wind | 0.7679 | 0.8726 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Biomass | 0.7758 | 1.0229 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Geothermal | 0.7818 | 0.9377 | 1.0000 | 0.0000 | 0.0000 |
| Primary Energy\|Gas | 0.8247 | 0.7934 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity | 0.8426 | 0.8687 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Hydro | 0.8495 | 0.8962 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Coal | 0.8511 | 0.8550 | 1.0000 | 0.0000 | 0.0000 |
| Carbon Sequestration\|CCS | 0.8890 | 1.0995 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Nuclear | 0.9190 | 0.9953 | 1.0000 | 0.0000 | 0.0000 |
| Primary Energy\|Coal | 0.9416 | 0.7552 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Solar | 0.9537 | 0.9114 | 1.0000 | 0.0000 | 0.0000 |
| Emissions\|Kyoto Gases | 1.0302 | 0.7888 | 1.0000 | 0.0000 | 0.0000 |
| Final Energy\|Liquids | 1.1486 | 0.9310 | 1.0000 | 0.0000 | 0.0000 |
| Secondary Energy\|Electricity\|Gas | 1.4103 | 0.9365 | 1.0000 | 0.0000 | 0.0000 |

### Variance Ratio Distribution

![Variance ratio distribution](figures/variance_fidelity_distribution.png)

### Median Variance Ratio by Variable

_Log scale — green = PASS, orange = WARN, red = FAIL. Bars left of centre = under-dispersed; right = over-dispersed._

![Variance ratio by variable](figures/variance_fidelity_by_variable.png)


---

## 11. Reconstruction Error Metrics

_Applies to reconstruction emulators only (1:1 correspondence between predicted
and ground truth scenarios). Normalised RMSE (nRMSE = RMSE / mean|ground truth|)
is dimensionless and comparable across variables. The portrait plot shows performance
across all variable-region pairs simultaneously. The temporal drift chart diagnoses
autoregressive error accumulation over the projection horizon._

_Error metrics results not found. Run `validate.py` with `--method_type reconstruction` to generate them._

