# Predicting Labor Force Participation in the Philippines

MAC-1 final project (structured-data machine learning). The model predicts the **labor force participation rate (LFPR, %)** of a sex and age group in a given Labor Force Survey (LFS) round. This is a regression task, scored with MSE.

All raw data comes from the Philippine Statistics Authority (PSA) OpenSTAT Labor Force Survey tables, April 2005 to September 2026. Values are persons in thousands and rates in percent.

## Main dataset

`data/processed/labor_force_dataset.csv` is the dataset the model trains on.

| | |
|---|---|
| Rows | 1,584 = 132 survey rounds x 12 groups (2 sexes x 6 age groups) |
| Columns | 27 |
| Target | `LFPR` = 100 x InLaborForce / (InLaborForce + NotInLaborForce) |
| Usable rows | 1,560 (rounds 0 and 1 have blank lag columns, so start at `round_id` 2) |

Columns, in file order:

| Block | Columns |
|---|---|
| Identifiers | `round_id`, `Date`, `Year`, `Month`, `MonthNum`, `Quarter`, `TimeIdx` |
| Group | `Sex`, `AgeGroup`, `Group`, `AgeMid` |
| Period labels | `MethodEra`, `CovidPhase` |
| Own history | `LFPR_prev`, `LFPR_prev_chg`, `Months_since_prev` |
| Conditions (previous round) | `UnempRate_prev`, `VisUnderRate_prev`, `Nat_UnempRate_prev`, `Nat_UnderRate_prev`, `Nat_WageShare_prev`, `Nat_SelfEmpShare_prev`, `Nat_UnpaidFamShare_prev` |
| Target | `LFPR`, `LFPR_Level` (optional classification label) |
| Reference only | `REF_InLF_k`, `REF_NotInLF_k` (the target is computed from these, never use them as features) |

Every column is explained in `docs/data_dictionary.csv`.

### Other files in `data/processed/`

| File | Rows | Purpose |
|---|---|---|
| `labor_force_occupation_2016plus.csv` | 1,044 | Same rows as the main dataset from `round_id` 45 (July 2016 onward, the first round with a previous occupation round), plus 10 previous-round occupation-mix shares. Used to test whether occupation helps. |
| `period_profiles_for_kmeans.csv` | 132 | One row per round with the 12 group LFPR values, for the K-Means extension. |

### Why 1,584 rows and not 10,000

All seven PSA tables are keyed by the same round and the same sex-age group, so combining them adds columns, not rows. Reaching 10,000 rows from these files would mean inventing rows (interpolation or synthetic data), which breaks the "original data" requirement. The honest ways to get more rows are finer tables, for example PSA region tables (region x sex x round) or microdata through a PSA data request. The guideline of 1,500 rows is a minimum with no upper limit.

## Setup and run (Windows)

Python 3.10 or newer is required. Open PowerShell in the repo folder.

```powershell
cd C:\Users\3rdre\Predicting-Labor-Force-1
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` first, or use `.venv\Scripts\activate.bat` in Command Prompt.

```powershell
python src/validate_raw_files.py
python src/build_dataset.py
python src/quick_model_check.py
jupyter lab
```

| Command | What it does |
|---|---|
| `python src/validate_raw_files.py` | Cross-checks the raw PSA files and writes `docs/validation_report.txt` |
| `python src/build_dataset.py` | Rebuilds everything in `data/processed/` and the data dictionaries in `docs/` |
| `python src/quick_model_check.py` | Baselines plus a few models on the time split, to confirm the data is learnable |
| `jupyter lab` | Opens JupyterLab for the project notebook in `notebooks/` |

The scripts find their files relative to the repo, so they work from any folder.

## Repository layout

```
Predicting-Labor-Force-1/
|-- README.md
|-- requirements.txt
|-- data/
|   |-- raw/psa/            7 PSA OpenSTAT CSV files, exactly as downloaded
|   |-- external/ilo/       ILOSTAT xlsx, kept for reference only, not used
|   `-- processed/          main dataset, occupation subset, K-Means profiles
|-- docs/                   data dictionaries and validation report
|-- notebooks/              project notebook goes here
`-- src/
    |-- labor_data.py       paths and the PSA file reader
    |-- data_dictionary.py  column descriptions
    |-- build_dataset.py
    |-- validate_raw_files.py
    `-- quick_model_check.py
```

## Suggested time-based 80/20 split

Hold out the most recent rounds so the model is tested on the future. A random split would let it see neighbouring months of the same group.

| Part | Rounds | Period | Rows |
|---|---|---|---|
| Train | `round_id` 2 to 105 | Oct 2005 to Jul 2024 | 1,248 |
| Test | `round_id` 106 to 131 | Aug 2024 to Sep 2026 | 312 |

Fit encoders and scalers on the training rows only.

## Reference results from the quick check

MSE in squared percentage points on the test rounds:

| Model | MSE |
|---|---|
| Baseline: train mean by sex-age group | 27.32 |
| Linear Regression | 25.89 |
| Baseline: previous round | 6.60 |
| Decision Tree (depth 8) | 4.64 |
| Random Forest (core features) | 3.48 |

These are a sanity check only. The notebook must do its own preprocessing, tuning and evaluation.

## Not used and why

- **ILOSTAT xlsx** (`data/external/ilo/`): it measures participation about 4 points below PSA (2019: 57.8 vs 61.3) and is not one of the approved repositories. It is kept only to explain the methodology-break years.
- **Occupation table in the main dataset**: it only starts in April 2016, so it lives in the separate 2016+ file.

## Caveats to document in the paper

- The data is aggregated by group, so the model predicts a group's participation rate, not whether one person is in the labor force.
- Rounds are quarterly until 2020 and monthly from 2021. Monthly rounds are noisier.
- July 2023 is an official PSA dip (national LFPR 60.0% against 66.1% in June 2023). It is kept as published.
- Lag features use only the previous round, so nothing from the current round leaks into a row.
- The `CovidPhase` cut-offs, `AgeMid` for 65+ (set to 70) and the `LFPR_Level` cut-offs are our own choices.
