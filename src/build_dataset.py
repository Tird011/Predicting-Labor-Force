import numpy as np
import pandas as pd

from data_dictionary import OCCUPATION_SHORT, main_frame, occupation_frame
from labor_data import DOCS_DIR, PROCESSED_DIR, load_rounds

AGES = {"15 - 24": ("15-24", 19.5), "25 - 34": ("25-34", 29.5), "35 - 44": ("35-44", 39.5),
        "45 - 54": ("45-54", 49.5), "55 - 64": ("55-64", 59.5), "65 ": ("65+", 70.0)}

MAIN_COLUMNS = [
    "round_id", "Date", "Year", "Month", "MonthNum", "Quarter", "TimeIdx",
    "Sex", "AgeGroup", "Group", "AgeMid", "MethodEra", "CovidPhase",
    "LFPR_prev", "LFPR_prev_chg", "Months_since_prev", "rm3", "rm6", "rm12", "rm24",
    "UnempRate_prev", "VisUnderRate_prev",
    "Nat_UnempRate_prev", "Nat_UnderRate_prev", "Nat_WageShare_prev",
    "Nat_SelfEmpShare_prev", "Nat_UnpaidFamShare_prev",
    "LFPR", "LFPR_Level", "REF_InLF_k", "REF_NotInLF_k",
]

in_lf = load_rounds("Persons in the Labor Force")
not_lf = load_rounds("Persons Not in the Labor Force")
unemployed = load_rounds("Unemployed Persons")
under = load_rounds("Visibly Underemployed")
class_of_worker = load_rounds("Number of Employed Persons by Class")
rates = load_rounds("Rates Key")
occupation = load_rounds("Number of Employed Persons by Major")

for table in (not_lf, unemployed, under, class_of_worker, rates):
    assert (table.date.values == in_lf.date.values).all()

n_rounds = len(in_lf)
national = pd.DataFrame({"round_id": range(n_rounds)})
national["Nat_UnempRate"] = rates["Unemployment Rate Both sexes"]
national["Nat_UnderRate"] = rates["Underemployment Rate Both sexes"]


def cow_column(start):
    return [c for c in class_of_worker.columns if c.startswith(start)][0]


national["Nat_WageShare"] = 100 * class_of_worker[cow_column("Wage and Salary")] / class_of_worker["Total"]
national["Nat_SelfEmpShare"] = 100 * class_of_worker[cow_column("Self-employed")] / class_of_worker["Total"]
national["Nat_UnpaidFamShare"] = 100 * class_of_worker[cow_column("Worked without pay")] / class_of_worker["Total"]
national_names = [c for c in national.columns if c.startswith("Nat_")]
for name in national_names:
    national[name + "_prev"] = national[name].shift(1)
national = national.drop(columns=national_names)

frames = []
for sex in ["Male", "Female"]:
    for key, (age_label, age_mid) in AGES.items():
        column = [c for c in in_lf.columns if c.startswith(f"{sex} {key}")][0]
        frames.append(pd.DataFrame({
            "round_id": range(n_rounds), "date": in_lf.date, "Year": in_lf.Year,
            "Month": in_lf.Month, "MonthNum": in_lf.MonthNum,
            "Sex": sex, "AgeGroup": age_label, "AgeMid": age_mid,
            "InLF": in_lf[column].values, "NotLF": not_lf[column].values,
            "Unemp": unemployed[column].values, "VisUnder": under[column].values,
        }))
panel = pd.concat(frames, ignore_index=True)
panel["Group"] = panel.Sex + " " + panel.AgeGroup

panel["LFPR"] = 100 * panel.InLF / (panel.InLF + panel.NotLF)
panel["UnempRate"] = 100 * panel.Unemp / panel.InLF
panel["VisUnderRate"] = 100 * panel.VisUnder / (panel.InLF - panel.Unemp)
panel = panel.sort_values(["Group", "round_id"]).reset_index(drop=True)

by_group = panel.groupby("Group")
panel["LFPR_prev"] = by_group.LFPR.shift(1)
panel["LFPR_prev_chg"] = panel.LFPR_prev - by_group.LFPR.shift(2)
panel["UnempRate_prev"] = by_group.UnempRate.shift(1)
panel["VisUnderRate_prev"] = by_group.VisUnderRate.shift(1)
panel["Months_since_prev"] = by_group.date.transform(lambda s: (s.dt.year * 12 + s.dt.month).diff())
for window in (3, 6, 12, 24):
    panel[f"rm{window}"] = by_group.LFPR.transform(lambda s, w=window: s.shift(1).rolling(w, min_periods=1).mean())
panel = panel.merge(national, on="round_id")

panel["Quarter"] = (panel.MonthNum - 1) // 3 + 1
panel["TimeIdx"] = (panel.Year - 2005) * 12 + panel.MonthNum - 1
panel["MethodEra"] = np.select([panel.Year < 2016, panel.Year < 2021], ["2005-2015", "2016-2020"], "2021+")
panel["CovidPhase"] = np.select([panel.date < "2020-03-01", panel.date < "2022-01-01"],
                                ["Pre-COVID", "COVID shock"], "Recovery")
panel["LFPR_Level"] = pd.cut(panel.LFPR, [0, 50, 80, 101], right=False,
                             labels=["Low (<50)", "Medium (50-79)", "High (80+)"]).astype(str)
panel["Date"] = panel.date.dt.strftime("%Y-%m-%d")
panel["REF_InLF_k"] = panel.InLF
panel["REF_NotInLF_k"] = panel.NotLF

main = (panel.sort_values(["round_id", "Sex", "AgeMid"], ascending=[True, False, True])
        [MAIN_COLUMNS].round(4).reset_index(drop=True))

occupation_columns = [c for c in occupation.columns if c not in ("Year", "Month", "MonthNum", "date", "Total")]
shares = pd.DataFrame({"date": occupation.date})
for column in occupation_columns:
    short = next(v for k, v in OCCUPATION_SHORT.items() if column.startswith(k))
    shares[f"Nat_Occ_{short}_Share"] = 100 * occupation[column] / occupation["Total"]
shares = pd.DataFrame({"date": in_lf.date}).merge(shares, on="date", how="left")
share_names = [c for c in shares.columns if c != "date"]
for name in share_names:
    shares[name + "_prev"] = shares[name].shift(1)
shares["round_id"] = range(n_rounds)
shares = shares[["round_id"] + [n + "_prev" for n in share_names]]
occupation_rows = (main.merge(shares, on="round_id", how="left")
                   .dropna(subset=[n + "_prev" for n in share_names]).round(4).reset_index(drop=True))
split_at = MAIN_COLUMNS.index("LFPR")
occupation_rows = occupation_rows[MAIN_COLUMNS[:split_at] + [n + "_prev" for n in share_names] + MAIN_COLUMNS[split_at:]]

profiles = panel.pivot(index="round_id", columns="Group", values="LFPR")
profiles.columns = ["LFPR_" + c.replace(" ", "_").replace("-", "_").replace("+", "plus") for c in profiles.columns]
profiles = profiles.reset_index().merge(
    main[["round_id", "Date", "Year", "Month", "CovidPhase"]].drop_duplicates(), on="round_id")
profiles = profiles[["round_id", "Date", "Year", "Month", "CovidPhase"]
                    + [c for c in profiles.columns if c.startswith("LFPR_")]].round(4)

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)
main.to_csv(PROCESSED_DIR / "labor_force_dataset.csv", index=False)
occupation_rows.to_csv(PROCESSED_DIR / "labor_force_occupation_2016plus.csv", index=False)
profiles.to_csv(PROCESSED_DIR / "period_profiles_for_kmeans.csv", index=False)
main_frame().to_csv(DOCS_DIR / "data_dictionary.csv", index=False)
occupation_frame().to_csv(DOCS_DIR / "data_dictionary_occupation.csv", index=False)

print(f"main dataset        : {main.shape[0]:5d} rows x {main.shape[1]} columns -> data/processed/labor_force_dataset.csv")
print(f"occupation subset   : {occupation_rows.shape[0]:5d} rows x {occupation_rows.shape[1]} columns -> data/processed/labor_force_occupation_2016plus.csv")
print(f"period profiles     : {profiles.shape[0]:5d} rows x {profiles.shape[1]} columns -> data/processed/period_profiles_for_kmeans.csv")
print(f"rounds {main.round_id.nunique()} | first {main.Date.iloc[0]} | last {main.Date.iloc[-1]}")
