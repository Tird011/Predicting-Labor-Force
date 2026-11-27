import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from checker import Checker
from data_dictionary import MAIN
from labor_data import PROCESSED_DIR

PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else PROCESSED_DIR / "labor_force_dataset.csv"

EXPECTED_COLUMNS = [row[0] for row in MAIN]
LAG_COLUMNS = ["LFPR_prev", "LFPR_prev_chg", "Months_since_prev", "rm3", "rm6", "rm12", "rm24", "UnempRate_prev", "VisUnderRate_prev",
               "Nat_UnempRate_prev", "Nat_UnderRate_prev", "Nat_WageShare_prev",
               "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev"]
TEXT_COLUMNS = ["Date", "Month", "Sex", "AgeGroup", "Group", "MethodEra", "CovidPhase", "LFPR_Level"]
PERCENT_COLUMNS = ["LFPR", "LFPR_prev", "UnempRate_prev", "VisUnderRate_prev", "Nat_UnempRate_prev",
                   "Nat_UnderRate_prev", "Nat_WageShare_prev", "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev"]
LEVELS = {
    "Sex": {"Male", "Female"},
    "AgeGroup": {"15-24", "25-34", "35-44", "45-54", "55-64", "65+"},
    "MethodEra": {"2005-2015", "2016-2020", "2021+"},
    "CovidPhase": {"Pre-COVID", "COVID shock", "Recovery"},
    "LFPR_Level": {"Low (<50)", "Medium (50-79)", "High (80+)"},
}

c = Checker(f"DATASET CLEANLINESS CHECK  |  {PATH.name}")

c.section("1. File and columns")
if not c.check("file exists", PATH.exists(), str(PATH)):
    sys.exit(c.finish())
d = pd.read_csv(PATH)
c.check("columns match the data dictionary, in order", list(d.columns) == EXPECTED_COLUMNS,
        f"{d.shape[1]} columns")
missing = [x for x in EXPECTED_COLUMNS if x not in d.columns]
extra = [x for x in d.columns if x not in EXPECTED_COLUMNS]
if missing or extra:
    c.note(f"missing columns: {missing} | unexpected columns: {extra}")
    sys.exit(c.finish())
c.check("dataset is not empty", len(d) > 0, f"{len(d)} rows")
c.warn("at least 1,500 rows (suggested minimum in the guidelines)", len(d) >= 1500, f"{len(d)} rows")
feature_rows = [row for row in MAIN if row[1].startswith("Feature")]
c.warn("at least 6 feature columns including a categorical one",
       len(feature_rows) >= 6 and any(row[2] == "category" for row in feature_rows),
       f"{len(feature_rows)} feature columns")

c.section("2. Duplicates and structure")
c.check("no duplicate rows", d.duplicated().sum() == 0, f"{d.duplicated().sum()} found")
c.check("no duplicate (round_id, Group) pairs", d.duplicated(["round_id", "Group"]).sum() == 0)
per_round = d.groupby("round_id").size()
c.check("every round has all 12 groups", (per_round == 12).all(), f"{d.round_id.nunique()} rounds")
c.check("round_id is contiguous from 0", sorted(d.round_id.unique()) == list(range(d.round_id.nunique())))
c.check("every group appears in every round", (d.groupby("Group").size() == d.round_id.nunique()).all())

c.section("3. Missing and infinite values")
nulls = d.isna().sum()
null_columns = list(nulls[nulls > 0].index)
c.check("blanks only in the lag columns", set(null_columns) <= set(LAG_COLUMNS), f"{len(null_columns)} lag columns have blanks")
null_rounds = sorted(int(x) for x in d[d.isna().any(axis=1)].round_id.unique())
c.check("blank rows only in rounds 0-1 (no previous round exists)", set(null_rounds) <= {0, 1}, f"rounds {null_rounds}")
usable = d[d.round_id >= 2]
c.check("zero missing values from round 2 onward", usable.isna().sum().sum() == 0, f"{len(usable)} usable rows")
numeric = d.select_dtypes("number")
c.check("no infinite values", not np.isinf(numeric).any().any())

c.section("4. Types and labels")
c.check("numeric columns are numeric", all(pd.api.types.is_numeric_dtype(d[x]) for x in
        ["round_id", "Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid", "LFPR", "REF_InLF_k", "REF_NotInLF_k"] + LAG_COLUMNS))
parsed = pd.to_datetime(d.Date, errors="coerce")
c.check("Date parses as a date in every row", parsed.notna().all())
c.check("no leading or trailing spaces in text columns", all((d[x] == d[x].str.strip()).all() for x in TEXT_COLUMNS))
for column, allowed in LEVELS.items():
    found = set(d[column].unique())
    c.check(f"{column} has only the expected levels", found == allowed, f"{sorted(found)}")
c.check("Group has the 12 expected levels", d.Group.nunique() == 12)

c.section("5. Value ranges")
c.check("all rates and shares are within 0-100",
        ((d[PERCENT_COLUMNS].dropna() >= 0) & (d[PERCENT_COLUMNS].dropna() <= 100)).all().all())
c.check("LFPR is within 0-100", d.LFPR.between(0, 100).all(), f"min {d.LFPR.min():.1f}, max {d.LFPR.max():.1f}")
c.check("Quarter is 1-4 and MonthNum is 1-12", d.Quarter.between(1, 4).all() and d.MonthNum.between(1, 12).all())
c.check("AgeMid is between 15 and 75", d.AgeMid.between(15, 75).all())
c.check("reference counts are positive", (d.REF_InLF_k > 0).all() and (d.REF_NotInLF_k > 0).all())
c.check("Months_since_prev is 1-6 months where present", d.Months_since_prev.dropna().between(1, 6).all(),
        f"values {sorted(float(x) for x in d.Months_since_prev.dropna().unique())}")
c.check("no constant columns", not [x for x in d.columns if d[x].nunique() <= 1])

c.section("6. Internal consistency")
recomputed = 100 * d.REF_InLF_k / (d.REF_InLF_k + d.REF_NotInLF_k)
c.check("LFPR equals 100 x InLF / (InLF + NotInLF)", (recomputed - d.LFPR).abs().max() < 1e-3,
        f"max diff {(recomputed - d.LFPR).abs().max():.5f}")
c.check("Group equals Sex + AgeGroup", (d.Group == d.Sex + " " + d.AgeGroup).all())
c.check("Date agrees with Year and MonthNum", ((parsed.dt.year == d.Year) & (parsed.dt.month == d.MonthNum)).all())
c.check("TimeIdx = months since Jan 2005", (d.TimeIdx == (d.Year - 2005) * 12 + d.MonthNum - 1).all())
c.check("Quarter agrees with MonthNum", (d.Quarter == (d.MonthNum - 1) // 3 + 1).all())
bins = pd.cut(d.LFPR, [0, 50, 80, 101], right=False, labels=["Low (<50)", "Medium (50-79)", "High (80+)"]).astype(str)
c.check("LFPR_Level agrees with LFPR", (bins == d.LFPR_Level).all())
by_round = d.groupby("round_id").Date.nunique()
c.check("one date per round", (by_round == 1).all())
round_dates = d.drop_duplicates("round_id").sort_values("round_id").Date
c.check("dates strictly increase with round_id", pd.to_datetime(round_dates).is_monotonic_increasing)

s = d.sort_values(["Group", "round_id"])
shifted = s.groupby("Group").LFPR.shift(1)
c.check("LFPR_prev is the same group's previous-round LFPR", np.allclose(shifted.fillna(-1), s.LFPR_prev.fillna(-1), atol=1e-4))
month_index = s.Year * 12 + s.MonthNum
gap = month_index.groupby(s.Group).diff()
c.check("Months_since_prev matches the real date gap", np.allclose(gap.fillna(-1), s.Months_since_prev.fillna(-1)))
for window in (3, 6, 12, 24):
    expected = s.groupby("Group").LFPR.transform(lambda x, w=window: x.shift(1).rolling(w, min_periods=1).mean())
    c.check(f"rm{window} is the mean of the previous {window} rounds of the same group (current round excluded)",
            np.allclose(expected.fillna(-1), s[f"rm{window}"].fillna(-1), atol=1e-3))
momentum = s.groupby("Group").LFPR_prev.diff()
c.check("LFPR_prev_chg matches previous rate minus the one before",
        np.allclose(momentum.fillna(-1), s.LFPR_prev_chg.fillna(-1), atol=1e-3))

c.section("7. Things to know (not errors)")
change = s.groupby("Group").LFPR.diff()
z = (change - change.mean()) / change.std()
extreme = s[z.abs() > 3.5]
c.warn("no extreme round-to-round jumps (|z| > 3.5)", len(extreme) == 0,
       f"{len(extreme)} official PSA values kept as published")
for _, row in extreme.sort_values("Date").iterrows():
    c.note(f"{row.Date}  {row.Group:13s}  {row.LFPR_prev:.1f} -> {row.LFPR:.1f}")
corr = usable[["LFPR_prev", "LFPR"]].corr().iloc[0, 1]
c.warn("LFPR_prev does not nearly copy the target", corr < 0.99,
       f"correlation {corr:.3f}; test models with and without it")

sys.exit(c.finish())
