import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import predict as engine
from checker import Checker

WIDTH = 72


def rule(char="-"):
    print(char * WIDTH)


def step(number, title):
    print()
    print(f"STEP {number}  {title}")
    rule()


def histogram(votes, bins=12, bar=34):
    counts, edges = np.histogram(votes, bins=bins)
    top = counts.max()
    for count, low, high in zip(counts, edges[:-1], edges[1:]):
        print(f"  {low:6.2f} - {high:6.2f} | {'#' * int(round(bar * count / top)):<{bar}} {count}")


def render(result):
    inp, feats = result["input"], result["features"]
    when = f"{engine.MONTH_NAMES[inp['month'] - 1]} {inp['year']}"
    print()
    rule("=")
    print("LABOR FORCE PARTICIPATION - MODEL PROCESSING TRACE")
    rule("=")

    step(1, "INPUT (what the user picks on the website)")
    print(f"  sex        : {inp['sex']}")
    print(f"  age group  : {inp['age_group']}")
    print(f"  survey date: {when}")

    step(2, "FEATURES (derived by fixed rules, no lookup of other data)")
    for key in ["Sex", "AgeGroup", "MethodEra", "CovidPhase", "Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]:
        print(f"  {key:11s}= {feats[key]}")

    step(3, "ENCODING + SCALING (inside the saved pipeline)")
    print("  one-hot columns that are ON:")
    for item in result["encoding"]:
        if item["name"].count("_") and item["value"] == 1.0:
            print(f"    [x] {item['name']}")
    print(f"  one-hot columns that are OFF: {sum(1 for i in result['encoding'] if i['value'] == 0.0)}")
    print("  numeric columns, standardized with the TRAINING mean and spread (z-scores):")
    for item in result["encoding"]:
        if item["name"] in ("Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"):
            print(f"    {item['name']:9s} {item['value']:+8.3f}")
    print(f"  total model input: {len(result['encoding'])} numbers")

    trees = result["trees"]
    if trees:
        step(4, f"{trees['count']} TREES VOTE (Random Forest)")
        print(f"  lowest vote {trees['min']:.2f} | median {trees['median']:.2f} | highest vote {trees['max']:.2f} | spread (std) {trees['std']:.2f}")
        histogram(np.array(trees["votes"]))

    step(5, "PREDICTION (the average of all votes)")
    print(f"  predicted participation rate : {result['prediction']:.1f} %")
    print(f"  honest error band            : {result['band']['low']:.1f} - {result['band']['high']:.1f} %   ({result['band']['basis']})")

    step(6, "REALITY CHECK (published PSA value)")
    if result["actual"] is None:
        print("  PSA ran no survey round in this month, so there is nothing to compare with.")
        print("  The prediction is the model's estimate for a month it never saw.")
    else:
        gap = result["prediction"] - result["actual"]
        print(f"  PSA published value : {result['actual']:.1f} %")
        print(f"  model minus actual  : {gap:+.2f} points")
        if result["in_training_data"]:
            print("  NOTE: this round is inside the data the saved model was fitted on, so this")
            print("        is a fit, not a forecast. The honest accuracy is the test result:")
            print(f"        MSE {result['model']['test_metrics']['MSE']:.2f}, RMSE {result['model']['test_metrics']['RMSE']:.2f} points on Aug 2024 - Sep 2026.")
    print()
    rule("=")
    print(f"model: {result['model']['name']} | feature set: {result['model']['feature_set']}")
    rule("=")


def choose(prompt, options):
    for i, option in enumerate(options, 1):
        print(f"  {i}) {option}")
    while True:
        raw = input(f"{prompt}: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        if raw in options:
            return raw
        print(f"  please enter a number 1-{len(options)}")


def ask_number(prompt, low, high):
    while True:
        raw = input(f"{prompt} ({low}-{high}): ").strip()
        if raw.isdigit() and low <= int(raw) <= high:
            return int(raw)
        print(f"  please enter a whole number between {low} and {high}")


def interactive():
    while True:
        print()
        print("Pick the inputs, exactly like the website will.")
        sex = choose("Sex", engine.SEXES)
        age = choose("Age group", engine.AGE_GROUPS)
        year = ask_number("Year", engine.FIRST_DATE.year, engine.LAST_DATE.year)
        month = ask_number("Month", 1, 12)
        try:
            render(engine.explain(sex, age, year, month))
        except ValueError as error:
            print(f"\ninput rejected: {error}")
        if input("\nAnother prediction? [Y/n]: ").strip().lower() in ("n", "no"):
            return


def show_series(sex, age, last):
    rows = engine.series(sex, age)[-last:]
    print()
    print(f"{sex} {age}: last {len(rows)} survey rounds (fit on rounds already seen in training)")
    print(f"{'date':12s}{'PSA actual':>12s}{'model':>10s}{'diff':>9s}")
    for row in rows:
        print(f"{row['date']:12s}{row['actual']:12.1f}{row['predicted']:10.1f}{row['predicted'] - row['actual']:+9.2f}")


def selftest():
    c = Checker("PREDICTION ENGINE SELF-TEST (CLI = notebook = future website)")
    pipeline, card = engine.load_model()
    history = engine.load_history()

    c.section("1. Model files")
    c.check("model and model card load", True, f"{card['model']} | feature set {card['feature_set']}")
    c.check("model is the expected Random Forest with 300 trees",
            hasattr(pipeline.named_steps["model"], "estimators_") and len(pipeline.named_steps["model"].estimators_) == 300)
    needed = card["categorical_features"] + card["numeric_features"]
    sample = engine.derive_features("Male", "25-34", 2020, 4)
    c.check("every feature the model needs can be derived from sex, age group, year, month", all(x in sample for x in needed),
            f"{len(needed)} features")

    c.section("2. Input validation (what the API will reject)")
    bad_inputs = {
        "unknown sex": ("Other", "25-34", 2020, 4),
        "unknown age group": ("Male", "20-30", 2020, 4),
        "month 13": ("Male", "25-34", 2020, 13),
        "month 0": ("Male", "25-34", 2020, 0),
        "before April 2005": ("Male", "25-34", 2005, 3),
        "after September 2026": ("Male", "25-34", 2026, 10),
        "year is not a number": ("Male", "25-34", "abc", 4),
    }
    for label, args in bad_inputs.items():
        try:
            engine.validate(*args)
            rejected = False
        except ValueError:
            rejected = True
        c.check(f"rejects: {label}", rejected)
    c.check("accepts the first and last allowed month", engine.validate("Male", "15-24", 2005, 4) and engine.validate("Female", "65+", 2026, 9))

    c.section("3. Features built for the website equal the features used in the notebook")
    built = pd.DataFrame([engine.derive_features(r.Sex, r.AgeGroup, int(r.Year), int(r.MonthNum)) for r in history.itertuples()])
    for column in ["Sex", "AgeGroup", "MethodEra", "CovidPhase", "Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]:
        c.check(f"{column} identical in all {len(history)} dataset rows", (built[column].values == history[column].values).all())

    c.section("4. Predictions")
    from_dataset = pipeline.predict(history[card["categorical_features"] + card["numeric_features"]])
    from_engine = pipeline.predict(engine.build_rows(built.to_dict("records"), card))
    c.check("engine rows give the same predictions as the dataset rows", np.allclose(from_dataset, from_engine, atol=1e-9),
            f"max diff {np.abs(from_dataset - from_engine).max():.2e}")
    c.check("all predictions are between 0 and 100", ((from_engine >= 0) & (from_engine <= 100)).all(),
            f"min {from_engine.min():.1f}, max {from_engine.max():.1f}")
    one = engine.explain("Female", "35-44", 2026, 9)
    again = engine.explain("Female", "35-44", 2026, 9)
    c.check("same input always gives the same output", one["prediction"] == again["prediction"])
    c.check("single prediction equals the pipeline's prediction", abs(one["prediction"] - float(from_engine[
        (history.Sex == "Female") & (history.AgeGroup == "35-44") & (history.Year == 2026) & (history.MonthNum == 9)][0])) < 1e-3)
    differs = {engine.explain(s, "35-44", 2026, 9)["prediction"] for s in engine.SEXES}
    c.check("changing the sex changes the prediction", len(differs) == 2)

    c.section("5. Processing trace")
    mean_votes = float(np.mean(one["trees"]["votes"]))
    c.check("300 tree votes were returned", one["trees"]["count"] == 300 and len(one["trees"]["votes"]) == 300)
    c.check("average of the tree votes equals the prediction", abs(mean_votes - one["prediction"]) < 5e-3,
            f"{mean_votes:.3f} vs {one['prediction']:.3f}")
    ones = [i for i in one["encoding"] if i["value"] == 1.0 and "_" in i["name"] and i["name"] not in ("TimeIdx",)]
    c.check("exactly 4 one-hot columns are on (sex, age group, era, COVID phase)", len(ones) == 4, f"{[i['name'] for i in ones]}")
    c.check("the encoded input has 19 numbers", len(one["encoding"]) == 19)
    c.check("error band surrounds the prediction", one["band"]["low"] <= one["prediction"] <= one["band"]["high"])

    c.section("6. Reality check data")
    c.check("a survey month returns the PSA value", engine.explain("Male", "25-34", 2024, 1)["actual"] is not None)
    c.check("a month without a survey round returns no PSA value", engine.explain("Male", "25-34", 2010, 2)["actual"] is None)
    line = engine.series("Male", "25-34")
    c.check("timeline has one point per survey round (132)", len(line) == 132, f"{len(line)} points")
    fit_rmse = float(np.sqrt(np.mean([(p["predicted"] - p["actual"]) ** 2 for p in line if p["in_training_data"]])))
    c.note(f"in-sample RMSE for Male 25-34: {fit_rmse:.2f} (a fit, lower than the honest test RMSE {card['test_metrics_train_only_model']['RMSE']:.2f})")
    return c.finish()


def main():
    parser = argparse.ArgumentParser(description="Run the saved labor force model the same way the website will.")
    parser.add_argument("--sex", type=str.capitalize, choices=engine.SEXES)
    parser.add_argument("--age-group", choices=engine.AGE_GROUPS)
    parser.add_argument("--year", type=int)
    parser.add_argument("--month", type=int)
    parser.add_argument("--json", action="store_true", help="print the raw response the API will send")
    parser.add_argument("--series", action="store_true", help="show actual versus model for the chosen group")
    parser.add_argument("--last", type=int, default=12, help="rounds shown by --series")
    parser.add_argument("--selftest", action="store_true", help="run the consistency checks")
    args = parser.parse_args()

    if args.selftest:
        return selftest()
    if args.series:
        if not (args.sex and args.age_group):
            parser.error("--series needs --sex and --age-group")
        show_series(args.sex, args.age_group, args.last)
        return 0
    if all(v is not None for v in (args.sex, args.age_group, args.year, args.month)):
        try:
            result = engine.explain(args.sex, args.age_group, args.year, args.month)
        except ValueError as error:
            print(f"input rejected: {error}")
            return 2
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            render(result)
        return 0
    if any(v is not None for v in (args.sex, args.age_group, args.year, args.month)):
        parser.error("give all four of --sex --age-group --year --month, or none for interactive mode")
    interactive()
    return 0


if __name__ == "__main__":
    sys.exit(main())
