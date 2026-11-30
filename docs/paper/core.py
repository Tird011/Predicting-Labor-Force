import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
CATEGORICAL = ["Sex", "AgeGroup", "MethodEra", "CovidPhase"]
CORE = ["Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]
AGE_ORDER = ["15-24", "25-34", "35-44", "45-54", "55-64", "65+"]
GROUP_ORDER = [f"{s} {a}" for s in ["Male", "Female"] for a in AGE_ORDER]
DATA = "/home/claude/repo/data/processed/labor_force_dataset.csv"


def load():
    data = pd.read_csv(DATA, parse_dates=["Date"])
    usable = data[data.round_id >= 2].reset_index(drop=True)
    rounds = np.sort(usable.round_id.unique())
    n_train = int(round(0.8 * len(rounds)))
    train = usable[usable.round_id.isin(rounds[:n_train])].reset_index(drop=True)
    test = usable[~usable.round_id.isin(rounds[:n_train])].reset_index(drop=True)
    return data, usable, train, test


def make_model():
    preprocess = ColumnTransformer([
        ("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("numbers", StandardScaler(), CORE),
    ])
    forest = RandomForestRegressor(n_estimators=300, max_depth=8, min_samples_leaf=3, max_features=0.6,
                                   random_state=SEED, n_jobs=-1)
    return Pipeline([("preprocess", preprocess), ("model", forest)])


def scores(actual, predicted):
    mse = mean_squared_error(actual, predicted)
    return {"MSE": mse, "RMSE": mse ** 0.5, "MAE": mean_absolute_error(actual, predicted), "R2": r2_score(actual, predicted)}
