import sys
import warnings

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

from labor_data import PROCESSED_DIR

warnings.filterwarnings("ignore")

MAIN_PATH = sys.argv[1] if len(sys.argv) > 1 else PROCESSED_DIR / "labor_force_dataset.csv"
OCCUPATION_PATH = PROCESSED_DIR / "labor_force_occupation_2016plus.csv"
LAST_TRAIN_ROUND = 105

CORE = ["Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]
CONDITIONS = ["UnempRate_prev", "VisUnderRate_prev", "Nat_UnempRate_prev", "Nat_UnderRate_prev",
              "Nat_WageShare_prev", "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev"]
OWN_LAG = ["LFPR_prev", "LFPR_prev_chg", "Months_since_prev"]
OCCUPATION_MIX = [c for c in pd.read_csv(OCCUPATION_PATH, nrows=1).columns if c.startswith("Nat_Occ_")] \
    if OCCUPATION_PATH.exists() else []
CATEGORICAL = ["Sex", "AgeGroup", "MethodEra", "CovidPhase"]
CATEGORICAL_GROUP = ["Group", "MethodEra", "CovidPhase"]


def split(frame):
    frame = frame[frame.round_id >= 2].reset_index(drop=True)
    return frame[frame.round_id <= LAST_TRAIN_ROUND], frame[frame.round_id > LAST_TRAIN_ROUND]


def evaluate(label, train, test, categorical, numeric, model):
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
                              ("num", StandardScaler(), numeric)])
    pipe = Pipeline([("prep", prep), ("model", model)]).fit(train[categorical + numeric], train.LFPR)
    mse = mean_squared_error(test.LFPR, pipe.predict(test[categorical + numeric]))
    print(f"{label:48s} MSE {mse:7.2f}  RMSE {mse ** 0.5:5.2f}")


def forest():
    return RandomForestRegressor(300, random_state=42, n_jobs=-1)


train, test = split(pd.read_csv(MAIN_PATH))
print(f"MAIN DATASET   rows {len(train) + len(test)} | train {len(train)} | test {len(test)}")
print(f"{'baseline: previous round':48s} MSE {mean_squared_error(test.LFPR, test.LFPR_prev):7.2f}")
group_mean = train.groupby("Group").LFPR.mean()
print(f"{'baseline: train mean by sex-age group':48s} MSE {mean_squared_error(test.LFPR, test.Group.map(group_mean)):7.2f}")
evaluate("Linear Regression | Group + core", train, test, CATEGORICAL_GROUP, CORE, LinearRegression())
evaluate("Decision Tree | Group + core", train, test, CATEGORICAL_GROUP, CORE, DecisionTreeRegressor(max_depth=8, random_state=42))
evaluate("Random Forest | core", train, test, CATEGORICAL, CORE, forest())
evaluate("Random Forest | core + conditions", train, test, CATEGORICAL, CORE + CONDITIONS, forest())
evaluate("Random Forest | core + own lag", train, test, CATEGORICAL, CORE + OWN_LAG, forest())
evaluate("Random Forest | core + conditions + own lag", train, test, CATEGORICAL, CORE + CONDITIONS + OWN_LAG, forest())

if OCCUPATION_MIX:
    train, test = split(pd.read_csv(OCCUPATION_PATH))
    print(f"\nOCCUPATION SUBSET (2016+)   rows {len(train) + len(test)} | train {len(train)} | test {len(test)}")
    evaluate("Random Forest | core", train, test, CATEGORICAL, CORE, forest())
    evaluate("Random Forest | core + occupation mix", train, test, CATEGORICAL, CORE + OCCUPATION_MIX, forest())
    evaluate("Random Forest | core + conditions + occupation", train, test, CATEGORICAL,
             CORE + CONDITIONS + OCCUPATION_MIX, forest())
