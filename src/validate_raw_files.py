import numpy as np
import pandas as pd

from labor_data import DOCS_DIR, read_table

lines = []


def say(text=""):
    print(text)
    lines.append(text)


tables = dict(
    IN=read_table("Persons in the Labor Force"),
    NOT=read_table("Persons Not in the Labor Force"),
    UN=read_table("Unemployed Persons"),
    VU=read_table("Visibly Underemployed"),
    CW=read_table("Number of Employed Persons by Class"),
    OC=read_table("Number of Employed Persons by Major"),
    RT=read_table("Rates Key"),
)


def rounds_only(table):
    return table[table.Month != "Annual"].reset_index(drop=True)


say("V1 same periods across files")
base = tables["IN"][["Year", "Month"]]
for key, table in tables.items():
    if key == "OC":
        aligned = table[["Year", "Month"]].merge(base, how="left", indicator=True)["_merge"].eq("both").all()
    else:
        aligned = (table[["Year", "Month"]].values == base.values).all()
    say(f"  {key:3s} rows={len(table):3d} aligned={aligned}")

I, N, U, V, C, R = [rounds_only(tables[k]) for k in ["IN", "NOT", "UN", "VU", "CW", "RT"]]

say("\nV2 participation from counts vs PSA published rate")
for sex, label in [("Both Sexes", "Both sexes"), ("Male", "Male"), ("Female", "Female")]:
    calculated = 100 * I[f"{sex} Total"] / (I[f"{sex} Total"] + N[f"{sex} Total"])
    published = R[f"Labor Force Participation Rate {label}"]
    say(f"  {sex:10s} max abs diff = {np.abs(calculated - published).max():.4f} points over {len(calculated)} rounds")

say("\nV3 employed + unemployed = labor force")
gap = C["Total"] + U["Both Sexes Total"] - I["Both Sexes Total"]
say(f"  max abs diff = {gap.abs().max():.3f} thousand")

say("\nV4 age groups sum to totals, male + female = both sexes")
for key, table in [("IN", I), ("NOT", N), ("UN", U), ("VU", V)]:
    worst = 0
    for sex in ["Both Sexes", "Male", "Female"]:
        parts = [c for c in table.columns if c.startswith(sex) and "Total" not in c]
        worst = max(worst, (table[parts].sum(axis=1) - table[f"{sex} Total"]).abs().max())
    split = (table["Male Total"] + table["Female Total"] - table["Both Sexes Total"]).abs().max()
    say(f"  {key:3s} age-sum max diff = {worst:.4f}   M+F max diff = {split:.4f}")

say("\nV5 class of worker and occupation parts sum to totals")
cow_columns = list(C.columns)
wage_parts = [c for c in cow_columns if c.startswith(("Worked for private household", "Worked for private establishment",
                                                      "Worked for government", "Worked with pay"))]
wage_total = [c for c in cow_columns if c.startswith("Wage and Salary")][0]
other_classes = [c for c in cow_columns if c not in ["Year", "Month", "Total", wage_total] + wage_parts]
say(f"  wage subtypes vs wage total: {(C[wage_parts].sum(axis=1) - C[wage_total]).abs().max():.3f}")
say(f"  wage + {len(other_classes)} other classes vs total: "
    f"{(C[wage_total] + C[other_classes].sum(axis=1) - C['Total']).abs().max():.3f}")
O = rounds_only(tables["OC"])
occupation_columns = [c for c in O.columns if c not in ("Year", "Month", "Total")]
say(f"  {len(occupation_columns)} occupation groups vs total: {(O[occupation_columns].sum(axis=1) - O['Total']).abs().max():.3f}")

say("\nV6 rates recomputed from counts")
unemployment = 100 * U["Both Sexes Total"] / I["Both Sexes Total"]
say(f"  unemployment rate max abs diff = {np.abs(unemployment - R['Unemployment Rate Both sexes']).max():.4f}")
employed = I["Both Sexes Total"] - U["Both Sexes Total"]
visible = 100 * V["Both Sexes Total"] / employed
gap = R["Underemployment Rate Both sexes"] - visible
say(f"  published underemployment minus visible-only: min {gap.min():.2f}, max {gap.max():.2f}, negative rounds {(gap < 0).sum()}")

say("\nV7 Annual rows vs mean of that year's rounds (both sexes labor force)")
everything = tables["IN"]
for year, block in everything.groupby("Year"):
    annual = block[block.Month == "Annual"]
    if annual.empty:
        continue
    mean_rounds = block[block.Month != "Annual"]["Both Sexes Total"].mean()
    relative = 100 * abs(annual["Both Sexes Total"].iloc[0] - mean_rounds) / mean_rounds
    if relative > 0.05:
        say(f"  {year}: annual differs from mean of rounds by {relative:.2f}%")
missing_years = sorted(set(everything.Year) - set(everything[everything.Month == "Annual"].Year))
say(f"  years without an Annual row: {missing_years}")

say("\nV8 largest round-to-round jumps in group participation")
records = []
for sex in ["Male", "Female"]:
    for column in [c for c in I.columns if c.startswith(sex + " ") and "Total" not in c]:
        rate = 100 * I[column] / (I[column] + N[column])
        change = rate.diff()
        for i in change.abs().nlargest(3).index:
            records.append((column, I.Year[i], I.Month[i], round(change[i], 1)))
jumps = pd.DataFrame(records, columns=["group", "Year", "Month", "jump"])
say(jumps.reindex(jumps.jump.abs().sort_values(ascending=False).index).head(8).to_string(index=False))

say("\nV9 PSA published headline values")
published = {("2024", "January"): 61.1, ("2024", "February"): 64.8, ("2024", "March"): 65.3, ("2024", "April"): 64.1,
             ("2024", "May"): 64.8, ("2024", "June"): 66.0, ("2024", "July"): 63.5}
rate_column = "Labor Force Participation Rate Both sexes"
for (year, month), value in published.items():
    in_file = R[(R.Year == int(year)) & (R.Month == month)][rate_column].iloc[0]
    say(f"  {month} {year}: file {in_file:.1f} vs PSA {value} {'OK' if abs(in_file - value) < 0.06 else 'DIFF'}")
annual_rates = tables["RT"]
annual_2019 = annual_rates[(annual_rates.Year == 2019) & (annual_rates.Month == "Annual")][rate_column].iloc[0]
say(f"  2019 annual: file {annual_2019:.1f} vs PSA 61.3")

DOCS_DIR.mkdir(parents=True, exist_ok=True)
(DOCS_DIR / "validation_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
