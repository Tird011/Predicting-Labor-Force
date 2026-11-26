import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from checker import Checker
from labor_data import PROCESSED_DIR

MAIN_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else PROCESSED_DIR / "labor_force_dataset.csv"
OCCUPATION_PATH = PROCESSED_DIR / "labor_force_occupation_2016plus.csv"
FIRST_USABLE_ROUND = 2
LAST_TRAIN_ROUND = 105

CORE_NUMERIC = ["Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]
CONDITIONS = ["UnempRate_prev", "VisUnderRate_prev", "Nat_UnempRate_prev", "Nat_UnderRate_prev",
              "Nat_WageShare_prev", "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev"]
OWN_LAG = ["LFPR_prev", "LFPR_prev_chg", "Months_since_prev"]
CATEGORICAL = ["Sex", "AgeGroup", "MethodEra", "CovidPhase"]
TARGET = "LFPR"
FORBIDDEN_FEATURES = ["LFPR", "LFPR_Level", "REF_InLF_k", "REF_NotInLF_k", "round_id", "Date", "Month", "Group"]


def has(module):
    return importlib.util.find_spec(module) is not None


def prepare(frame):
    frame = frame[frame.round_id >= FIRST_USABLE_ROUND].reset_index(drop=True)
    return frame[frame.round_id <= LAST_TRAIN_ROUND].copy(), frame[frame.round_id > LAST_TRAIN_ROUND].copy(), frame


def check_split(c, label, train, test, usable, feature_sets, strict_ratio=True):
    c.section(f"{label}: split")
    c.check("train and test are not empty", len(train) > 0 and len(test) > 0, f"train {len(train)} | test {len(test)}")
    share = len(test) / (len(train) + len(test))
    ratio_ok = 0.17 <= share <= 0.23
    if strict_ratio:
        c.check("test share is about 20% (80/20 rule)", ratio_ok, f"test {share:.1%}")
    else:
        c.warn("test share is about 20% (80/20 rule)", ratio_ok,
               f"test {share:.1%}; this subset reuses the main test rounds so results stay comparable")
    c.check("train and test share no round", set(train.round_id).isdisjoint(set(test.round_id)))
    c.check("every test round is later than every train round", train.round_id.max() < test.round_id.max()
            and train.round_id.max() < test.round_id.min(),
            f"train ends {train.Date.max()} | test starts {test.Date.min()}")
    c.check("whole rounds only (all 12 groups on the same side)",
            (train.groupby("round_id").size() == 12).all() and (test.groupby("round_id").size() == 12).all())
    c.check("every group is present in both train and test", set(train.Group) == set(test.Group) == set(usable.Group))

    c.section(f"{label}: features")
    all_features = sorted({x for cols in feature_sets.values() for x in cols})
    c.check("all feature columns exist", all(x in usable.columns for x in all_features))
    c.check("no forbidden column used as a feature", not set(all_features) & set(FORBIDDEN_FEATURES),
            f"{sorted(set(all_features) & set(FORBIDDEN_FEATURES))}")
    c.check("no missing values in any feature or the target (train and test)",
            usable[all_features + [TARGET]].isna().sum().sum() == 0)
    c.check("no infinite values in numeric features", not np.isinf(usable[[x for x in all_features if x not in CATEGORICAL]]).any().any())
    c.check("no constant feature in train", all(train[x].nunique() > 1 for x in all_features))
    for column in CATEGORICAL:
        unseen = set(test[column]) - set(train[column])
        c.check(f"{column}: test has no level unseen in train", not unseen, f"{sorted(unseen)}" if unseen else "")
    leakers = [x for x in all_features if x not in CATEGORICAL
               and abs(np.corrcoef(train[x], train[TARGET])[0, 1]) > 0.999]
    c.check("no feature is an exact copy of the target", not leakers, f"{leakers}" if leakers else "")
    outside = (test[TARGET] < train[TARGET].min()) | (test[TARGET] > train[TARGET].max())
    c.warn("test targets stay inside the training range", outside.sum() == 0,
           f"{outside.sum()} test rows outside; tree models cannot extrapolate")
    c.note("Year and TimeIdx in test are later than anything in train; this is expected for a time split")


def smoke_test(c, label, train, test, feature_sets):
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_squared_error
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    c.section(f"{label}: training smoke test (not the real model)")
    group_mean = train.groupby("Group")[TARGET].mean()
    baseline = mean_squared_error(test[TARGET], test.Group.map(group_mean))
    c.note(f"baseline MSE (train mean by sex-age group): {baseline:.2f}")
    for name, numeric in feature_sets.items():
        forest_mse = None
        prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
                                  ("num", StandardScaler(), numeric)])
        for model_name, model in [("Linear Regression", LinearRegression()),
                                  ("Random Forest (50 trees)", RandomForestRegressor(50, random_state=42, n_jobs=-1))]:
            pipe = Pipeline([("prep", prep), ("model", model)])
            try:
                pipe.fit(train[CATEGORICAL + numeric], train[TARGET])
                prediction = pipe.predict(test[CATEGORICAL + numeric])
                finite = np.isfinite(prediction).all()
                mse = mean_squared_error(test[TARGET], prediction)
            except Exception as error:
                c.check(f"{name} | {model_name} fits and predicts", False, str(error)[:80])
                continue
            c.check(f"{name} | {model_name} fits and predicts", finite and len(prediction) == len(test), f"MSE {mse:.2f}")
            if "Forest" in model_name:
                forest_mse = mse
        scaler = pipe.named_steps["prep"].named_transformers_["num"]
        c.check(f"{name}: scaler was fitted on the {len(train)} train rows only", int(scaler.n_samples_seen_) == len(train))
        width = pipe.named_steps["prep"].transform(test[CATEGORICAL + numeric]).shape[1]
        c.check(f"{name}: test is transformed to {width} columns with the train encoders", width > len(numeric))
        if forest_mse is not None:
            c.warn(f"{name}: Random Forest beats the group-mean baseline", forest_mse < baseline,
                   f"{forest_mse:.2f} vs {baseline:.2f}")


c = Checker("TRAINING READINESS CHECK")

c.section("Environment")
c.check("python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])
for module in ["pandas", "numpy", "sklearn"]:
    c.check(f"{module} is installed", has(module))
for module in ["matplotlib", "seaborn", "plotly", "jupyterlab"]:
    c.warn(f"{module} is installed", has(module), "needed for the notebook plots" if not has(module) else "")
sklearn_ready = has("sklearn")
if sklearn_ready:
    import sklearn
    c.note(f"scikit-learn {sklearn.__version__} | pandas {pd.__version__} | numpy {np.__version__}")

c.section("Files")
c.check("main dataset exists", MAIN_PATH.exists(), str(MAIN_PATH))
if not MAIN_PATH.exists():
    sys.exit(c.finish())

main = pd.read_csv(MAIN_PATH)
train, test, usable = prepare(main)
main_sets = {
    "core": CORE_NUMERIC,
    "core + conditions": CORE_NUMERIC + CONDITIONS,
    "core + conditions + own lag": CORE_NUMERIC + CONDITIONS + OWN_LAG,
}
check_split(c, "MAIN DATASET", train, test, usable, main_sets)
if sklearn_ready:
    smoke_test(c, "MAIN DATASET", train, test, main_sets)

if OCCUPATION_PATH.exists():
    occupation = pd.read_csv(OCCUPATION_PATH)
    occ_cols = [x for x in occupation.columns if x.startswith("Nat_Occ_")]
    o_train, o_test, o_usable = prepare(occupation)
    occ_sets = {"core + occupation mix": CORE_NUMERIC + occ_cols}
    check_split(c, "OCCUPATION SUBSET", o_train, o_test, o_usable, occ_sets, strict_ratio=False)
    if sklearn_ready:
        smoke_test(c, "OCCUPATION SUBSET", o_train, o_test, occ_sets)
else:
    c.warn("occupation subset file exists", False, "run src/build_dataset.py")

sys.exit(c.finish())
