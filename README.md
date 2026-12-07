# Cross-Africa Satellite Prediction

Can satellite imagery stand in for a missing household survey? This project predicts 7 subnational development outcomes from the [Global Data Lab](https://globaldatalab.org) (GDL) for 538 regions in 53 African countries, using [MOSAIKS](https://www.mosaiks.org) satellite features and ridge regression. The outcomes are the International Wealth Index (IWI), the poverty rate, child stunting, under-5 mortality, DTP3 vaccination coverage, the gender gap in schooling and the Subnational Human Development Index (SHDI). Every country is predicted by a model trained only on the other countries, as it would be for a country with no recent survey.

The predictions are compared with baselines that use no imagery, split into skill at telling countries apart and skill at ranking regions within a country, stress-tested, and translated into what they would mean for targeting programs at the worst-off regions.

## Key findings

- **Imagery predicts wealth in unseen countries, but not health.** Pooled R² is 0.72 for poverty, 0.62 for IWI and 0.47 for SHDI, but only 0.12–0.16 for stunting, under-5 mortality and the gender schooling gap, and below 0 for DTP3 coverage.
- **Most of that accuracy comes from telling countries apart.** Within countries, R² is 0.22 for IWI and about 0 for poverty; population density alone does as well.
- **North Africa carries much of the headline number.** Scored on sub-Saharan countries only, R² falls to 0.27 for poverty and 0.36 for IWI and SHDI.
- **The predictions find few of the worst-off regions.** Choosing the poorest 10% of regions, they find 11 of 46, no more than an average of neighboring regions.
- **Surveys still matter.** Each region's previous survey (median age 5 years) beats the best imagery model for IWI, poverty and SHDI. Recalibrating the predictions to a new survey of a quarter of a country's regions improves them for every outcome, for example from 0.42 to 0.71 for SHDI.

## Repository layout

```
analysis/            the 8 notebooks and helpers.py (shared paths, outcome names and functions)
data/raw/            raw inputs (not committed; see data/raw/README.md for how to download them)
data/processed/      merged labels and feature tables (created by NBK 1 and NBK 2)
results/             tables written by the notebooks (CSV; created when the notebooks run)
figures/             figures written by the notebooks (created when the notebooks run)
requirements.txt     Python dependencies (Python 3.14)
```

`data/processed/`, `results/` and `figures/` are not committed; running the notebooks recreates them.

## Setup

1. Download the raw data into `data/raw/` following [data/raw/README.md](data/raw/README.md). All 3 sources are free but need an account.
2. Create a Python 3.14 environment and install the dependencies:
   ```bash
   uv venv --python 3.14
   uv pip install -r requirements.txt
   ```
   Without uv: `python -m venv .venv`, activate it, then `pip install -r requirements.txt`.
3. Open the notebooks in `analysis/` and select the `.venv` kernel. The figures use the Arial font.

## Running the analysis

Run the notebooks in order with **Restart → Run All**. Each one reads files written by the ones before it, so rerun the later notebooks after changing an earlier one or `helpers.py`.

| NBK | Notebook | What it does |
|---|---|---|
| 1 | `build_data` | Measures how old survey data are; merges MOSAIKS features with GDL outcomes; keeps the survey closest to 2019 and records each region's previous survey |
| 2 | `augment_labels` | Adds regional population, part of Africa, centroids, area, population density and national statistics |
| 3 | `loco_prediction` | Leave-one-country-out ridge regression against 3 baselines (training mean, population density, nearest regions); splits R² into between- and within-country parts |
| 4 | `comparison_models` | Imagery combined with density and nearest regions; a nonlinear model; national statistics; the previous survey; bootstrap intervals over countries |
| 5 | `accuracy_variation` | Country characteristics and ranking skill; DHS vs MICS; distance from the training data; what the predictions track |
| 6 | `robustness` | Shuffled-label check; random and part-of-Africa splits; North Africa set aside or excluded from training; survey timing; area-weighted features; minimum country size; multiple-comparison corrections |
| 7 | `policy_and_fairness` | Targeting the worst-off at every threshold from 5% to 50%; how errors fall by group; a small local survey (recalibrate or refit); prediction intervals |
| 8 | `figures` | Figure bank: redraws every figure in one publication style from saved results only, without refitting models |

## Where each result comes from

All tables are written to `results/`.

| NBK | Tables |
|---|---|
| 1 | `survey_gaps_by_country.csv`, `coverage_by_outcome.csv`, `coverage_by_country.csv`, `region_definitions.csv` |
| 3 | `loco_summary.csv` (headline accuracy and baselines), `r2_decomposition.csv`, `loco_metrics.csv` (per country), `loco_predictions.csv` (per region), `penalty_cv_curves.csv` |
| 4 | `combined_model_results.csv`, `combined_model_bootstrap.csv`, `national_statistics_comparison.csv`, `previous_survey_comparison.csv`, `realistic_alternatives_predictions.csv`, `combined_scale_check.csv`, `nonlinear_sensitivity.csv` |
| 5 | `explain_accuracy.csv`, `survey_source_bias.csv`, `distribution_shift.csv`, `distribution_shift_per_country.csv`, `interpretability.csv` |
| 6 | `null_check.csv`, `random_vs_loco.csv`, `split_ladder.csv`, `split_ladder_by_part.csv`, `bootstrap_countries.csv`, `sub_saharan_sensitivity.csv`, `sub_saharan_refit.csv`, `survey_window_check.csv`, `area_weighted_check.csv`, `min_regions_sensitivity.csv`, `multiple_comparisons.csv` |
| 7 | `targeting_counterfactual.csv`, `targeting_counterfactual_ci.csv`, `targeting_thresholds.csv`, `targeting_misses.csv`, `targeting_recall_by_group.csv`, `fairness_errors.csv`, `fairness_worst_quintile.csv`, `fairness_after_recalibration.csv`, `local_data_predictions.csv`, `local_data_summary.csv`, `conformal_*.csv` |

NBK 5–7 also save quick-look PNGs to `figures/`. NBK 8 saves the publication figures to `figures/paper/` as a PDF (for the paper).

## Figures in the report

The figure bank's file names follow their own numbering.
| Report | Shows | File |
|---|---|---|
| Figure 1 | How old subnational survey data are | `fig1_survey_gaps` |
| Figure 5 | Accuracy by model, and its split between and within countries | `fig9_accuracy_split` |
| Figure 6 | The influence of North Africa, with a map of the poverty rate | `fig3_north_africa` |
| Figure 7 | Map of within-country ranking skill | `fig5_rho_map` |
| Figure 8 | Map of the poorest regions that targeting reaches and misses | `fig8_targeting_map` |
| Figure 9 | The previous survey, and a small new survey | `fig10_surveys` |
| Figure A1 | Data availability by country | `figS4_data_availability` |
| Figure A2 | Tuning of the ridge penalty and of k | `figS5_tuning` |
| Figure A3 | The shuffled-label check | `figS8_null_check` |
| Figure A4 | Accuracy under random, country and part-of-Africa splits | `figS3_split_ladder` |
| Figure A5 | Country characteristics and ranking skill | `fig6_country_characteristics` |
| Figure A6 | Targeting at every threshold | `figS10_targeting_thresholds` |


## Data sources

- Global Data Lab subnational indicators: Smits, J. and Permanyer, I. (2019). The Subnational Human Development Database. *Scientific Data*, 6, 190038. https://doi.org/10.1038/sdata.2019.38
- MOSAIKS features: Rolf, E., Proctor, J., Carleton, T., and others (2021). A generalizable and accessible approach to machine learning with global satellite imagery. *Nature Communications*, 12, 4392. https://doi.org/10.1038/s41467-021-24638-z

The raw data are not redistributed here because of the providers' license terms.
