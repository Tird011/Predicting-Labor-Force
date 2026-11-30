# FFLFP: Machine Learning Versus Persistence: Forecasting Filipino Labor Force Participation by Sex and Age Group

MAC-1 final project (structured-data machine learning). FFLFP stands for Forecasting Filipino Labor Force Participation. The paper is in `docs/paper/main.pdf`; it compares the model with a persistence rule (the average of each group's last three rounds), and the two are statistically tied. The model predicts the **labor force participation rate (LFPR, %)** of a sex and age group in a given Labor Force Survey (LFS) round. This is a regression task, scored with MSE.

All raw data comes from the Philippine Statistics Authority (PSA) OpenSTAT Labor Force Survey tables, April 2005 to September 2026. Values are persons in thousands and rates in percent.

## Main dataset

`data/processed/labor_force_dataset.csv` is the dataset the model trains on.

| | |
|---|---|
| Rows | 1,584 = 132 survey rounds x 12 groups (2 sexes x 6 age groups) |
| Columns | 31 |
| Target | `LFPR` = 100 x InLaborForce / (InLaborForce + NotInLaborForce) |
| Usable rows | 1,560 (rounds 0 and 1 have blank lag columns, so start at `round_id` 2) |

Columns, in file order:

| Block | Columns |
|---|---|
| Identifiers | `round_id`, `Date`, `Year`, `Month`, `MonthNum`, `Quarter`, `TimeIdx` |
| Group | `Sex`, `AgeGroup`, `Group`, `AgeMid` |
| Period labels | `MethodEra`, `CovidPhase` |
| Own history | `LFPR_prev`, `LFPR_prev_chg`, `Months_since_prev`, `rm3`, `rm6`, `rm12`, `rm24` (mean of the group's previous 3/6/12/24 rounds) |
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
python tools/run_all_checks.py
python src/quick_model_check.py
jupyter lab
```

Open `notebooks/project_code.ipynb` in JupyterLab (or VS Code) and choose Kernel > Restart & Run All. It takes about 2 to 5 minutes, mostly the Random Forest grid search.

| Command | What it does |
|---|---|
| `python src/validate_raw_files.py` | Cross-checks the raw PSA files and writes `docs/validation_report.txt` |
| `python src/build_dataset.py` | Rebuilds everything in `data/processed/` and the data dictionaries in `docs/` |
| `python tools/run_all_checks.py` | Runs the cleanliness and training-readiness checks and prints READY or NOT READY |
| `python src/quick_model_check.py` | Baselines plus a few models on the time split, to confirm the data is learnable |
| `jupyter lab` | Opens JupyterLab for the project notebook in `notebooks/` |

The scripts find their files relative to the repo, so they work from any folder.

## Repository layout

```
Predicting-Labor-Force-1/
|-- README.md
|-- requirements.txt
|-- api/                    FastAPI backend that serves the model to the website
|   |-- main.py             app factory: CORS, gzip, error handlers, routers
|   |-- config.py           settings (CORS origins from LFPR_CORS_ORIGINS)
|   |-- engine.py           connects the API to src/predict.py
|   |-- schemas.py          typed request and response models
|   `-- routers/            system.py (health, meta, rounds) and model.py (predict, explain, pattern, series)
|-- web/                    React + Vite website (see web/README.md)
|-- data/
|   |-- raw/psa/            7 PSA OpenSTAT CSV files, exactly as downloaded
|   |-- external/ilo/       ILOSTAT xlsx, kept for reference only, not used
|   `-- processed/          main dataset, occupation subset, K-Means profiles
|-- docs/                   data dictionaries and validation report
|-- notebooks/
|   `-- project_code.ipynb  the full 10-stage project notebook, runs from the raw files
|-- models/                 saved model and model card (created by the notebook)
|-- tools/
|   |-- run_all_checks.py       runs every check below
|   |-- check_clean.py          is the dataset clean and internally consistent
|   |-- check_training_ready.py is it ready for the 80/20 split and model training
|   |-- predict_cli.py          runs the saved model the way the website will, step by step
|   |-- check_api.py            starts the API in memory and tests every endpoint
|   `-- checker.py              PASS / WARN / FAIL printer used by the checks
`-- src/
    |-- labor_data.py       paths and the PSA file reader
    |-- data_dictionary.py  column descriptions
    |-- build_dataset.py
    |-- validate_raw_files.py
    |-- quick_model_check.py
    `-- predict.py          shared prediction engine used by the notebook checks, the CLI and the API
```

## Quality checks

Run `python tools/run_all_checks.py` after every rebuild. It exits with an error code if anything fails, so it also works in scripts.

| Script | What it checks |
|---|---|
| `tools/check_clean.py` | Columns against the data dictionary, duplicates, missing values, labels and types, value ranges, and that every derived column (target, dates, lags) agrees with its source columns |
| `tools/check_training_ready.py` | Environment and packages, the train/test split (whole rounds, test strictly later, 20% share), forbidden or leaking features, unseen categories, and a quick fit of Linear Regression and Random Forest to prove the encoders and scalers work on train only |

Each line is `[PASS]`, `[WARN]` or `[FAIL]`. WARN lines are things to know and mention in the paper, such as the 9 extreme PSA jumps that are kept as published. Pass a CSV path as an argument to check a different file, for example `python tools/check_clean.py data/processed/labor_force_occupation_2016plus.csv`.

## Try the saved model from the terminal

After the notebook has created `models/lfpr_model.joblib`, `tools/predict_cli.py` runs the model exactly the way the website will: validate the input, derive the features, encode and scale them, let the 300 trees vote, and compare with the published PSA value.

```powershell
python tools/predict_cli.py
python tools/predict_cli.py --sex Female --age-group 35-44 --year 2026 --month 9
python tools/predict_cli.py --sex Female --age-group 35-44 --year 2026 --month 9 --json
python tools/predict_cli.py --series --sex Female --age-group 55-64 --last 12
python tools/predict_cli.py --selftest
```

| Command | What it does |
|---|---|
| no arguments | Interactive menu: pick sex, age group, year and month |
| four options | One prediction with the full processing trace |
| `--json` | The exact response the website API will send |
| `--series` | PSA actual versus model for the last rounds of one group |
| `--selftest` | 33 checks: input rules, features equal the notebook's, tree votes average to the prediction |

The shared logic lives in `src/predict.py`, so the notebook, this tool and the future API cannot drift apart. Dates are limited to April 2005 to September 2026, the range the model was trained on. The saved model was refitted on all 1,560 usable rows, so for past rounds the comparison with PSA is a fit, not a forecast. The honest accuracy is the test result (MSE 3.23, RMSE 1.80 points).

## Run the API

```
pip install -r requirements.txt
python tools/check_api.py
uvicorn api.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive documentation. Every endpoint is a GET under `/api/v1`:

| Endpoint | Returns |
|---|---|
| `/health` | whether the saved model loaded |
| `/meta` | sexes, age groups, allowed date range, model name, test metrics |
| `/rounds` | the 132 survey rounds (for snapping the date picker) |
| `/predict?sex=&age_group=&year=&month=` | prediction, error band, PSA actual and the 3-round lookup when it is a survey month |
| `/explain?...` | everything in `/predict` plus the 19 encoded inputs and the 300 tree votes |
| `/pattern?year=&month=` | all 12 sex and age groups for one date |
| `/patterns` | every survey round with all 12 groups, predicted and actual (the website loads this once) |
| `/series?sex=&age_group=` | actual, predicted and lookup for every survey round of one group |

Bad input returns 422 with a readable `detail`; a missing model returns 503. The React dev server on port 5173 is allowed by CORS; set `LFPR_CORS_ORIGINS` to a comma-separated list to change it. See `docs/api_architecture.md` for the design.

## Run the website

Two terminals, both from the repo root with the venv active for the first:

```
uvicorn api.main:app --reload --port 8000
cd web && npm install && npm run dev
```

Open http://localhost:5173. Needs Node 20 or newer. Details in `web/README.md`.

## Suggested time-based 80/20 split

Hold out the most recent rounds so the model is tested on the future. A random split would let it see neighbouring months of the same group.

| Part | Rounds | Period | Rows |
|---|---|---|---|
| Train | `round_id` 2 to 105 | Oct 2005 to Jul 2024 | 1,248 |
| Test | `round_id` 106 to 131 | Aug 2024 to Sep 2026 | 312 |

Fit encoders and scalers on the training rows only.

## Results (from the notebook, test = Aug 2024 to Sep 2026)

MSE in squared percentage points on the 26 test rounds:

| Method | MSE |
|---|---|
| Baseline: group average | 27.32 |
| Baseline: previous round | 6.60 |
| Baseline: recent average of the previous 3 rounds (window chosen by training-only CV) | 3.44 |
| Tuned Random Forest (core features, final model) | 3.23 |

The honest reading: the final model clearly beats the weak baselines but is **statistically tied with the recent-average lookup** (difference +0.22, 95% bootstrap interval -0.63 to +1.43), and across seven backtest cut points the lookup is better on average (5.16 against 7.14). The model's value is that it needs no recent survey data, so it can answer for any sex, age group and date in the simulation. The notebook (Stage 8c-2) shows all of this.

## Not used and why

- **ILOSTAT xlsx** (`data/external/ilo/`): it measures participation about 4 points below PSA (2019: 57.8 vs 61.3) and is not one of the approved repositories. It is kept only to explain the methodology-break years.
- **Occupation table in the main dataset**: it only starts in April 2016, so it lives in the separate 2016+ file.

## Caveats to document in the paper

- The data is aggregated by group, so the model predicts a group's participation rate, not whether one person is in the labor force.
- Rounds are quarterly until 2020 and monthly from 2021. Monthly rounds are noisier.
- July 2023 is an official PSA dip (national LFPR 60.0% against 66.1% in June 2023). It is kept as published.
- Lag features use only the previous round, so nothing from the current round leaks into a row.
- The `CovidPhase` cut-offs, `AgeMid` for 65+ (set to 70) and the `LFPR_Level` cut-offs are our own choices.
