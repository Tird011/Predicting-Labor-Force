# API architecture

## Request flow

```
Browser (React + Vite, port 5173)
        |  GET /api/v1/...  (JSON)
        v
FastAPI app (api/main.py, port 8000)
  middleware: CORS -> gzip
  routers:    system.py  /health /meta /rounds
              model.py   /predict /explain /pattern /series
  validation: query types in schemas.py (Literal sex and age group, year 2005-2026, month 1-12)
        |
        v
Prediction engine (src/predict.py)       the only place that knows how features are built
  validate()        date range April 2005 - September 2026
  derive_features() Sex, AgeGroup, MethodEra, CovidPhase, Year, MonthNum, Quarter, TimeIdx, AgeMid
  build_rows()      columns in the order the model card lists
  load_model()      models/lfpr_model.joblib + models/model_card.json, loaded once and cached
  load_history()    data/processed/labor_force_dataset.csv, for PSA actuals and the 3-round lookup
        |
        v
scikit-learn Pipeline: OneHotEncoder + StandardScaler -> RandomForestRegressor (300 trees)
```

## Design decisions

| Decision | Reason |
|---|---|
| FastAPI, not Go or Java | the model is a scikit-learn file, so only Python can load it; the forest takes most of the ~40 ms, the framework well under 1 ms |
| One shared engine | the notebook checks, the terminal tool and the API call the same functions, so they cannot drift apart; `tools/check_api.py` checks that API answers equal engine answers |
| Model loaded once at startup | loading the 5.5 MB file per request would cost far more than predicting |
| Forest predicts with one worker | the saved model has `n_jobs=-1`, which starts a worker pool for every single-row prediction; one worker is about twice as fast and gives the same numbers (difference below 1e-13) |
| GET only, read-only | nothing is stored, so requests are safe to repeat and cache, and CORS stays simple |
| `/pattern` returns 12 groups in one call | the main website view needs the full sex by age pattern; one request instead of twelve |
| Lookup shown next to every prediction | the notebook found the model ties a 3-round average; the website shows both so the comparison is visible, not hidden |
| Versioned prefix `/api/v1` | a later model with different inputs can live at `/api/v2` without breaking the site |
| 422 for bad input, 503 for a missing model | the front end can show a clear message for each case |

## Limits

- The error band is the test RMSE (plus or minus 1.80 points), not a calibrated interval. The spread of the 300 tree votes is smaller than the real error and should be shown as model agreement, not as uncertainty.
- Dates outside April 2005 to September 2026 are refused, because the model has never seen them.
- Past survey rounds were part of the final refit, so the PSA actual next to a past prediction is a fit, not a test. The honest test error comes from the train-only model in the notebook.
