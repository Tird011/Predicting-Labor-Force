import sys, glob
import numpy as np
import pandas as pd

IN_DIR = sys.argv[1] if len(sys.argv) > 1 else "."
OUT_DIR = sys.argv[2] if len(sys.argv) > 2 else "engineered"

MONTH_NUM = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], 1)}
AGES = {"15 - 24": ("15-24", 19.5), "25 - 34": ("25-34", 29.5), "35 - 44": ("35-44", 39.5),
        "45 - 54": ("45-54", 49.5), "55 - 64": ("55-64", 59.5), "65 ": ("65+", 70.0)}

def load(prefix):
    f = glob.glob(f"{IN_DIR}/{prefix}*.csv")[0]
    df = pd.read_csv(f, skiprows=1, na_values=["."])
    df = df.dropna(subset=df.columns[2:], how="all")
    df = df[df.Month != "Annual"].copy()
    df["Year"] = df.Year.astype(int)
    df["MonthNum"] = df.Month.map(MONTH_NUM)
    df["date"] = pd.to_datetime(dict(year=df.Year, month=df.MonthNum, day=1))
    return df.sort_values("date").reset_index(drop=True)

inlf, notlf = load("Persons in the Labor Force"), load("Persons Not in the Labor Force")
unemp, visund = load("Unemployed Persons"), load("Visibly Underemployed")
cow, rates = load("Number of Employed Persons by Class"), load("Rates Key")
for t in (notlf, unemp, visund, cow, rates):
    assert (t.date.values == inlf.date.values).all()

nat = pd.DataFrame({"round_id": range(len(inlf)), "date": inlf.date})
nat["Nat_UnempRate"] = rates["Unemployment Rate Both sexes"]
nat["Nat_UnderRate"] = rates["Underemployment Rate Both sexes"]
col = lambda start: [c for c in cow.columns if c.startswith(start)][0]
nat["Nat_WageShare"] = 100 * cow[col("Wage and Salary")] / cow["Total"]
nat["Nat_SelfEmpShare"] = 100 * cow[col("Self-employed")] / cow["Total"]
nat["Nat_UnpaidFamShare"] = 100 * cow[col("Worked without pay")] / cow["Total"]
for c in [c for c in nat.columns if c.startswith("Nat_")]:
    nat[c + "_prev"] = nat[c].shift(1)
nat = nat.drop(columns=[c for c in nat.columns if c.startswith("Nat_") and not c.endswith("_prev")])

rows = []
for sex in ["Male", "Female"]:
    for key, (age_label, age_mid) in AGES.items():
        name = f"{sex} {key}"
        c = [x for x in inlf.columns if x.startswith(name)][0]
        g = pd.DataFrame({"round_id": range(len(inlf)), "Year": inlf.Year, "Month": inlf.Month,
                          "MonthNum": inlf.MonthNum, "date": inlf.date,
                          "Sex": sex, "AgeGroup": age_label, "AgeMid": age_mid,
                          "InLF": inlf[c].values, "NotLF": notlf[c].values,
                          "Unemp": unemp[c].values, "VisUnder": visund[c].values})
        rows.append(g)
df = pd.concat(rows, ignore_index=True)
df["Group"] = df.Sex + " " + df.AgeGroup

df["LFPR"] = 100 * df.InLF / (df.InLF + df.NotLF)
df["UnempRate"] = 100 * df.Unemp / df.InLF
df["VisUnderRate"] = 100 * df.VisUnder / (df.InLF - df.Unemp)
df = df.sort_values(["Group", "round_id"]).reset_index(drop=True)

g = df.groupby("Group")
df["LFPR_prev"] = g.LFPR.shift(1)
df["LFPR_prev_chg"] = df.LFPR_prev - g.LFPR.shift(2)
df["UnempRate_prev"] = g.UnempRate.shift(1)
df["VisUnderRate_prev"] = g.VisUnderRate.shift(1)
df["Months_since_prev"] = g.date.transform(lambda s: (s.dt.year * 12 + s.dt.month).diff())
df = df.merge(nat.drop(columns="date"), on="round_id")

df["Quarter"] = (df.MonthNum - 1) // 3 + 1
df["TimeIdx"] = (df.Year - 2005) * 12 + df.MonthNum - 1
df["MethodEra"] = np.select([df.Year < 2016, df.Year < 2021],
                            ["2005-2015", "2016-2020"], "2021+")
df["CovidPhase"] = np.select([df.date < "2020-03-01", df.date < "2022-01-01"],
                             ["Pre-COVID", "COVID shock"], "Recovery")
df["LFPR_Level"] = pd.cut(df.LFPR, [0, 50, 80, 101], right=False,
                          labels=["Low (<50)", "Medium (50-79)", "High (80+)"]).astype(str)

df["REF_InLF_k"], df["REF_NotInLF_k"] = df.InLF, df.NotLF

cols = ["round_id", "Year", "Month", "MonthNum", "Quarter", "TimeIdx",
        "Sex", "AgeGroup", "Group", "AgeMid", "MethodEra", "CovidPhase",
        "LFPR_prev", "LFPR_prev_chg", "Months_since_prev",
        "UnempRate_prev", "VisUnderRate_prev",
        "Nat_UnempRate_prev", "Nat_UnderRate_prev", "Nat_WageShare_prev",
        "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev",
        "LFPR", "LFPR_Level", "REF_InLF_k", "REF_NotInLF_k"]
out = df.sort_values(["round_id", "Sex", "AgeMid"], ascending=[True, False, True])[cols]
out = out.round(4).reset_index(drop=True)

prof = df.pivot(index="round_id", columns="Group", values="LFPR")
prof.columns = ["LFPR_" + c.replace(" ", "_").replace("-", "_").replace("+", "plus") for c in prof.columns]
prof = prof.reset_index().merge(out[["round_id", "Year", "Month", "CovidPhase"]].drop_duplicates(), on="round_id")
prof = prof[["round_id", "Year", "Month", "CovidPhase"] + [c for c in prof.columns if c.startswith("LFPR_")]].round(4)

import os
os.makedirs(OUT_DIR, exist_ok=True)
out.to_csv(f"{OUT_DIR}/labor_model_dataset.csv", index=False)
prof.to_csv(f"{OUT_DIR}/period_profiles_for_kmeans.csv", index=False)
print("model dataset:", out.shape, "| period profiles:", prof.shape)
print("rounds:", out.round_id.nunique(), "| first:", out.iloc[0][["Year", "Month"]].tolist(),
      "| last:", out.iloc[-1][["Year", "Month"]].tolist())
