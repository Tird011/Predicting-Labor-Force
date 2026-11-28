import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "lfpr_model.joblib"
CARD_PATH = ROOT / "models" / "model_card.json"
DATA_PATH = ROOT / "data" / "processed" / "labor_force_dataset.csv"

SEXES = ["Male", "Female"]
AGE_MID = {"15-24": 19.5, "25-34": 29.5, "35-44": 39.5, "45-54": 49.5, "55-64": 59.5, "65+": 70.0}
AGE_GROUPS = list(AGE_MID)
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
FIRST_DATE = pd.Timestamp(2005, 4, 1)
LAST_DATE = pd.Timestamp(2026, 9, 1)


@lru_cache(maxsize=1)
def load_model():
    if not MODEL_PATH.exists() or not CARD_PATH.exists():
        raise FileNotFoundError(f"Saved model not found in {MODEL_PATH.parent}. Run notebooks/project_code.ipynb first.")
    pipeline = joblib.load(MODEL_PATH)
    model = pipeline.named_steps.get("model")
    if hasattr(model, "n_jobs"):
        model.n_jobs = 1
    return pipeline, json.loads(CARD_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_history():
    return pd.read_csv(DATA_PATH)


def meta():
    _, card = load_model()
    return {
        "sexes": SEXES,
        "age_groups": AGE_GROUPS,
        "first_date": FIRST_DATE.strftime("%Y-%m"),
        "last_date": LAST_DATE.strftime("%Y-%m"),
        "model": card["model"],
        "feature_set": card["feature_set"],
        "test_metrics": card["test_metrics_train_only_model"],
        "train_period": card["train_period"],
        "test_period": card["test_period"],
    }


def validate(sex, age_group, year, month):
    if sex not in SEXES:
        raise ValueError(f"sex must be one of {SEXES}, got {sex!r}")
    if age_group not in AGE_MID:
        raise ValueError(f"age_group must be one of {AGE_GROUPS}, got {age_group!r}")
    try:
        year, month = int(year), int(month)
    except (TypeError, ValueError):
        raise ValueError("year and month must be whole numbers")
    if not 1 <= month <= 12:
        raise ValueError(f"month must be between 1 and 12, got {month}")
    stamp = pd.Timestamp(year=year, month=month, day=1)
    if stamp < FIRST_DATE or stamp > LAST_DATE:
        raise ValueError(f"date must be between {FIRST_DATE:%B %Y} and {LAST_DATE:%B %Y}, got {stamp:%B %Y}")
    return sex, age_group, year, month


def derive_features(sex, age_group, year, month):
    stamp = pd.Timestamp(year=year, month=month, day=1)
    if year < 2016:
        era = "2005-2015"
    elif year < 2021:
        era = "2016-2020"
    else:
        era = "2021+"
    if stamp < pd.Timestamp(2020, 3, 1):
        phase = "Pre-COVID"
    elif stamp < pd.Timestamp(2022, 1, 1):
        phase = "COVID shock"
    else:
        phase = "Recovery"
    return {
        "Sex": sex, "AgeGroup": age_group, "MethodEra": era, "CovidPhase": phase,
        "Year": year, "MonthNum": month, "Quarter": (month - 1) // 3 + 1,
        "TimeIdx": (year - 2005) * 12 + month - 1, "AgeMid": AGE_MID[age_group],
    }


def build_rows(feature_dicts, card):
    columns = card["categorical_features"] + card["numeric_features"]
    missing = sorted({c for f in feature_dicts for c in columns if c not in f})
    if missing:
        raise RuntimeError(f"The saved model needs inputs that a simulator cannot supply: {missing}")
    return pd.DataFrame(feature_dicts)[columns]


LOOKUP_COLUMN = "rm3"


def survey_row(sex, age_group, year, month):
    history = load_history()
    hit = history[(history.Sex == sex) & (history.AgeGroup == age_group)
                  & (history.Year == year) & (history.MonthNum == month)]
    return None if hit.empty else hit.iloc[0]


def actual_value(sex, age_group, year, month):
    hit = survey_row(sex, age_group, year, month)
    if hit is None:
        return None, False
    return float(hit.LFPR), bool(hit.round_id >= 2)


def lookup_value(sex, age_group, year, month):
    hit = survey_row(sex, age_group, year, month)
    if hit is None or LOOKUP_COLUMN not in hit.index or pd.isna(hit[LOOKUP_COLUMN]):
        return None
    return round(float(hit[LOOKUP_COLUMN]), 3)


def rounds():
    history = load_history()
    table = history.drop_duplicates("round_id").sort_values("round_id")
    return [{"round_id": int(r.round_id), "date": r.Date, "year": int(r.Year), "month": int(r.MonthNum),
             "in_training_data": bool(r.round_id >= 2)} for r in table.itertuples()]


def explain(sex, age_group, year, month):
    sex, age_group, year, month = validate(sex, age_group, year, month)
    pipeline, card = load_model()
    features = derive_features(sex, age_group, year, month)
    row = build_rows([features], card)
    preprocess = pipeline.named_steps["preprocess"]
    model = pipeline.named_steps["model"]

    encoded = preprocess.transform(row)
    encoded = np.asarray(encoded.todense() if hasattr(encoded, "todense") else encoded, dtype=np.float32)
    names = [name.split("__", 1)[1] for name in preprocess.get_feature_names_out()]
    prediction = float(pipeline.predict(row)[0])

    trees = None
    if isinstance(model, RandomForestRegressor):
        votes = np.array([tree.predict(encoded)[0] for tree in model.estimators_])
        trees = {
            "count": int(len(votes)), "min": float(votes.min()), "median": float(np.median(votes)),
            "max": float(votes.max()), "std": float(votes.std()), "votes": [round(float(v), 4) for v in votes],
        }

    rmse = card["test_metrics_train_only_model"]["RMSE"]
    actual, in_training = actual_value(sex, age_group, year, month)
    return {
        "input": {"sex": sex, "age_group": age_group, "year": year, "month": month},
        "features": features,
        "encoding": [{"name": n, "value": round(float(v), 4)} for n, v in zip(names, encoded[0])],
        "prediction": round(prediction, 3),
        "band": {"low": round(max(0.0, prediction - rmse), 3), "high": round(min(100.0, prediction + rmse), 3),
                 "basis": f"test RMSE {rmse:.2f} points"},
        "actual": None if actual is None else round(actual, 3),
        "lookup": {"value": lookup_value(sex, age_group, year, month),
                   "basis": "mean of the same group's previous 3 survey rounds"},
        "in_training_data": in_training,
        "trees": trees,
        "model": {"name": card["model"], "feature_set": card["feature_set"],
                  "test_metrics": card["test_metrics_train_only_model"]},
    }


def predict(sex, age_group, year, month):
    result = explain(sex, age_group, year, month)
    result.pop("trees")
    result.pop("encoding")
    return result


def series(sex, age_group):
    if sex not in SEXES or age_group not in AGE_MID:
        raise ValueError("unknown sex or age group")
    pipeline, card = load_model()
    history = load_history()
    group = history[(history.Sex == sex) & (history.AgeGroup == age_group)].sort_values("round_id")
    features = [derive_features(sex, age_group, int(r.Year), int(r.MonthNum)) for r in group.itertuples()]
    predicted = pipeline.predict(build_rows(features, card))
    return [{"date": r.Date, "actual": round(float(r.LFPR), 3), "predicted": round(float(p), 3),
             "lookup": None if LOOKUP_COLUMN not in group.columns or pd.isna(getattr(r, LOOKUP_COLUMN))
             else round(float(getattr(r, LOOKUP_COLUMN)), 3),
             "in_training_data": bool(r.round_id >= 2)} for r, p in zip(group.itertuples(), predicted)]


def pattern(year, month):
    validate(SEXES[0], AGE_GROUPS[0], year, month)
    year, month = int(year), int(month)
    pipeline, card = load_model()
    pairs = [(sex, age) for sex in SEXES for age in AGE_GROUPS]
    features = [derive_features(sex, age, year, month) for sex, age in pairs]
    predicted = pipeline.predict(build_rows(features, card))
    rmse = card["test_metrics_train_only_model"]["RMSE"]
    cells = []
    for (sex, age), value in zip(pairs, predicted):
        actual, in_training = actual_value(sex, age, year, month)
        cells.append({"sex": sex, "age_group": age, "prediction": round(float(value), 3),
                      "actual": None if actual is None else round(actual, 3),
                      "lookup": lookup_value(sex, age, year, month), "in_training_data": in_training})
    return {"year": year, "month": month, "era": features[0]["MethodEra"], "covid_phase": features[0]["CovidPhase"],
            "band_half_width": round(rmse, 3), "is_survey_round": cells[0]["actual"] is not None, "cells": cells}


def patterns():
    pipeline, card = load_model()
    history = load_history().sort_values(["round_id", "Sex", "AgeGroup"])
    table = history.drop_duplicates("round_id")
    feature_rows, keys = [], []
    for row in history.itertuples():
        feature_rows.append(derive_features(row.Sex, row.AgeGroup, int(row.Year), int(row.MonthNum)))
        keys.append(row)
    predicted = pipeline.predict(build_rows(feature_rows, card))
    by_round = {}
    for row, value in zip(keys, predicted):
        lookup = None if pd.isna(getattr(row, LOOKUP_COLUMN)) else round(float(getattr(row, LOOKUP_COLUMN)), 3)
        by_round.setdefault(int(row.round_id), []).append(
            {"sex": row.Sex, "age_group": row.AgeGroup, "prediction": round(float(value), 3),
             "actual": round(float(row.LFPR), 3), "lookup": lookup, "in_training_data": bool(row.round_id >= 2)})
    rmse = card["test_metrics_train_only_model"]["RMSE"]
    out = []
    for r in table.itertuples():
        features = derive_features("Male", "15-24", int(r.Year), int(r.MonthNum))
        out.append({"round_id": int(r.round_id), "date": r.Date, "year": int(r.Year), "month": int(r.MonthNum),
                    "era": features["MethodEra"], "covid_phase": features["CovidPhase"],
                    "in_training_data": bool(r.round_id >= 2), "cells": by_round[int(r.round_id)]})
    return {"band_half_width": round(rmse, 3), "test_start": card["test_period"][0], "rounds": out}
