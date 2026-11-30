import json
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from labor_data import DOCS_DIR, PROCESSED_DIR
from significance import diebold_mariano, per_round_losses, round_bootstrap

warnings.filterwarnings("ignore")

SEED = 42
LAST_TRAIN_ROUND = 105
CUT_ROUNDS = [60, 70, 80, 90, 100, 110, 120]
CATEGORICAL = ["Sex", "AgeGroup", "MethodEra", "CovidPhase"]
CORE = ["Year", "MonthNum", "Quarter", "TimeIdx", "AgeMid"]
HISTORY = ["LFPR_prev", "rm3"]
CROSS = ["Opp_prev", "Below_prev", "Above_prev", "Opp_chg", "Below_chg", "Above_chg"]
AGE_ORDER = ["15-24", "25-34", "35-44", "45-54", "55-64", "65+"]
GROUP_ORDER = [f"{s} {a}" for s in ["Male", "Female"] for a in AGE_ORDER]
BEST = dict(n_estimators=300, max_depth=8, min_samples_leaf=3, max_features=0.6)
DATA_PATH = sys.argv[1] if len(sys.argv) > 1 else PROCESSED_DIR / "labor_force_dataset.csv"
OUT_PATH = DOCS_DIR / "revision_results.json"


def pipeline(numeric, categorical=CATEGORICAL, **params):
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
                              ("num", StandardScaler(), numeric)])
    forest = RandomForestRegressor(random_state=SEED, n_jobs=-1, **(params or BEST))
    return Pipeline([("prep", prep), ("model", forest)])


def metrics(actual, predicted):
    mse = mean_squared_error(actual, predicted)
    return {"mse": mse, "rmse": mse ** 0.5, "mae": mean_absolute_error(actual, predicted),
            "r2": r2_score(actual, predicted)}


def add_cross_group(frame):
    frame = frame.copy()
    prev = frame.pivot(index="round_id", columns="Group", values="LFPR_prev")
    chg = frame.pivot(index="round_id", columns="Group", values="LFPR_prev_chg")
    opposite = {"Male": "Female", "Female": "Male"}

    def lookup(table, row, sex, age_index):
        if age_index < 0 or age_index >= len(AGE_ORDER):
            return np.nan
        return table.at[row.round_id, f"{sex} {AGE_ORDER[age_index]}"]

    rows = []
    for row in frame.itertuples():
        i = AGE_ORDER.index(row.AgeGroup)
        rows.append([lookup(prev, row, opposite[row.Sex], i), lookup(prev, row, row.Sex, i - 1),
                     lookup(prev, row, row.Sex, i + 1), lookup(chg, row, opposite[row.Sex], i),
                     lookup(chg, row, row.Sex, i - 1), lookup(chg, row, row.Sex, i + 1)])
    cross = pd.DataFrame(rows, columns=CROSS, index=frame.index)
    for prev_col, chg_col in [("Below_prev", "Below_chg"), ("Above_prev", "Above_chg")]:
        cross[prev_col] = cross[prev_col].fillna(frame.LFPR_prev)
        cross[chg_col] = cross[chg_col].fillna(frame.LFPR_prev_chg)
    return pd.concat([frame, cross], axis=1)


def add_seasonal_naive(frame):
    frame = frame.copy()
    key = frame.set_index(["Group", "Date"]).LFPR
    last_year = frame.Date - pd.DateOffset(years=1)
    values = [key.get((g, d), np.nan) for g, d in zip(frame.Group, last_year)]
    frame["SeasonalNaive"] = pd.Series(values, index=frame.index).fillna(frame.LFPR_prev)
    return frame


def holt_forecast(history, steps):
    fit = ExponentialSmoothing(np.asarray(history, dtype=float), trend="add", damped_trend=True,
                               initialization_method="estimated").fit()
    return fit.forecast(steps)


def classical_baselines(data, train, test):
    out = {}
    fixed = {"last_value": [], "last3_mean": [], "linear_trend": [], "holt_damped": []}
    rolling_holt, rolling_trend = [], []
    index = []
    for group in GROUP_ORDER:
        hist = data[(data.Group == group) & (data.round_id <= LAST_TRAIN_ROUND)].sort_values("round_id")
        ahead = test[test.Group == group].sort_values("round_id")
        steps = len(ahead)
        recent = hist.tail(24)
        slope, intercept = np.polyfit(recent.TimeIdx, recent.LFPR, 1)
        fixed["last_value"] += [hist.LFPR.iloc[-1]] * steps
        fixed["last3_mean"] += [hist.LFPR.tail(3).mean()] * steps
        fixed["linear_trend"] += list(intercept + slope * ahead.TimeIdx)
        fixed["holt_damped"] += list(holt_forecast(hist.LFPR, steps))
        full = data[data.Group == group].sort_values("round_id")
        for row in ahead.itertuples():
            past = full[full.round_id < row.round_id]
            rolling_holt.append(holt_forecast(past.LFPR, 1)[0])
            window = past.tail(12)
            s, c = np.polyfit(window.TimeIdx, window.LFPR, 1)
            rolling_trend.append(c + s * row.TimeIdx)
        index += list(ahead.index)
    for name, values in fixed.items():
        out[f"fixed_{name}"] = pd.Series(values, index=index).loc[test.index]
    out["rolling_previous_round"] = test.LFPR_prev
    out["rolling_recent_average_3"] = test.rm3
    out["rolling_seasonal_naive"] = test.SeasonalNaive
    out["rolling_holt_damped"] = pd.Series(rolling_holt, index=index).loc[test.index]
    out["rolling_linear_trend_12"] = pd.Series(rolling_trend, index=index).loc[test.index]
    return out


def regime_feature(data, train_rounds):
    profiles = data.pivot(index="round_id", columns="Group", values="LFPR")[GROUP_ORDER]
    scaler = StandardScaler().fit(profiles.loc[train_rounds])
    km = KMeans(n_clusters=3, n_init=10, random_state=SEED).fit(scaler.transform(profiles.loc[train_rounds]))
    labels = pd.Series(km.predict(scaler.transform(profiles)), index=profiles.index)
    previous = labels.shift(1)
    return data.round_id.map(previous).fillna(labels.iloc[0]).astype(int).astype(str)


def round_splits(frame, n_splits=5, first_fraction=0.5):
    ids = np.sort(frame.round_id.unique())
    start = int(first_fraction * len(ids))
    block = (len(ids) - start) // n_splits
    splits = []
    for i in range(n_splits):
        cut = start + i * block
        end = len(ids) if i == n_splits - 1 else cut + block
        splits.append((ids[:cut], ids[cut:end]))
    return splits


def half_year(date):
    return f"{date.year}{'H1' if date.month <= 6 else 'H2'}"


def main():
    data = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    data = add_seasonal_naive(add_cross_group(data))
    usable = data[data.round_id >= 2].reset_index(drop=True)
    train = usable[usable.round_id <= LAST_TRAIN_ROUND].reset_index(drop=True)
    test = usable[usable.round_id > LAST_TRAIN_ROUND].reset_index(drop=True)
    dates = data.drop_duplicates("round_id").set_index("round_id").Date
    results = {"data": {"usable_rows": len(usable), "train_rows": len(train), "test_rows": len(test),
                        "train_period": [str(dates[train.round_id.min()].date()), str(dates[LAST_TRAIN_ROUND].date())],
                        "test_period": [str(dates[LAST_TRAIN_ROUND + 1].date()), str(dates[test.round_id.max()].date())]}}

    final = pipeline(CORE).fit(train[CATEGORICAL + CORE], train.LFPR)
    test_pred = final.predict(test[CATEGORICAL + CORE])
    results["final_model"] = metrics(test.LFPR, test_pred)

    per_round = per_round_losses(test, test.LFPR, test_pred, test.rm3)
    results["bootstrap_vs_recent_average"] = round_bootstrap(per_round, reps=10000, seed=SEED)
    results["dm_round_level_vs_recent_average"] = diebold_mariano(per_round.model, per_round.baseline)
    ordered = test.assign(pred=test_pred).sort_values(["round_id", "Group"])
    results["dm_row_level_lag5_normal"] = diebold_mariano((ordered.LFPR - ordered.pred) ** 2,
                                                          (ordered.LFPR - ordered.rm3) ** 2, lag=5, small_sample=False)
    for name, column in [("previous_round", "LFPR_prev")]:
        pr = per_round_losses(test, test.LFPR, test_pred, test[column])
        results[f"dm_round_level_vs_{name}"] = diebold_mariano(pr.model, pr.baseline)
    group_mean = test.Group.map(train.groupby("Group").LFPR.mean())
    pr = per_round_losses(test, test.LFPR, test_pred, group_mean)
    results["dm_round_level_vs_group_average"] = diebold_mariano(pr.model, pr.baseline)

    backtest = []
    for cut in CUT_ROUNDS:
        past = usable[usable.round_id <= cut]
        ahead = usable[(usable.round_id > cut) & (usable.round_id <= cut + 10)]
        model = clone(final).fit(past[CATEGORICAL + CORE], past.LFPR)
        pred = model.predict(ahead[CATEGORICAL + CORE])
        pr = per_round_losses(ahead, ahead.LFPR, pred, ahead.rm3)
        dm = diebold_mariano(pr.model, pr.baseline)
        backtest.append({"cut_round": cut, "cut_date": str(dates[cut].date()), "train_rounds": int(past.round_id.nunique()),
                         "test_rounds": int(ahead.round_id.nunique()), "model_mse": float(pr.model.mean()),
                         "baseline_mse": float(pr.baseline.mean()), "difference": float(pr.model.mean() - pr.baseline.mean()),
                         "winner": "model" if pr.model.mean() < pr.baseline.mean() else "recent average",
                         "dm_p": dm["p_value"]})
    results["backtest"] = backtest
    stacked = pd.DataFrame(backtest)
    results["backtest_summary"] = {"model_mean": float(stacked.model_mse.mean()), "baseline_mean": float(stacked.baseline_mse.mean()),
                                   "mean_difference": float(stacked.difference.mean()),
                                   "model_wins": int((stacked.winner == "model").sum()), "cuts": len(stacked)}

    folds = []
    for i, (fit_ids, check_ids) in enumerate(round_splits(train), 1):
        fit = train[train.round_id.isin(fit_ids)]
        check = train[train.round_id.isin(check_ids)]
        pred = clone(final).fit(fit[CATEGORICAL + CORE], fit.LFPR).predict(check[CATEGORICAL + CORE])
        folds.append({"fold": i, "check_start": str(dates[check_ids.min()].date()), "check_end": str(dates[check_ids.max()].date()),
                      "train_rounds": len(fit_ids), "check_rounds": len(check_ids),
                      "model_mse": mean_squared_error(check.LFPR, pred), "baseline_mse": mean_squared_error(check.LFPR, check.rm3)})
    results["cv_folds"] = folds
    results["cv_mean_model_mse"] = float(np.mean([f["model_mse"] for f in folds]))

    periods = test.assign(sq_model=(test.LFPR - test_pred) ** 2, sq_base=(test.LFPR - test.rm3) ** 2,
                          period=test.Date.map(half_year))
    results["test_periods"] = [{"period": p, "rounds": int(g.round_id.nunique()), "model_mse": float(g.sq_model.mean()),
                                "baseline_mse": float(g.sq_base.mean())} for p, g in periods.groupby("period")]

    train_stats = train.groupby("Group").LFPR.agg(["mean", "std"])
    groups = []
    for group in GROUP_ORDER:
        g = test[test.Group == group]
        p = test_pred[test.Group.to_numpy() == group]
        dm = diebold_mariano((g.LFPR - p) ** 2, (g.LFPR - g.rm3) ** 2)
        drift = (g.LFPR.mean() - train_stats.at[group, "mean"]) / train_stats.at[group, "std"]
        groups.append({"group": group, "model_mse": float(((g.LFPR - p) ** 2).mean()),
                       "baseline_mse": float(((g.LFPR - g.rm3) ** 2).mean()),
                       "model_bias": float((p - g.LFPR).mean()), "test_sd": float(g.LFPR.std()),
                       "drift_sd": float(drift), "dm_p": dm["p_value"]})
    for row in groups:
        row["difference"] = row["model_mse"] - row["baseline_mse"]
        row["winner"] = "model" if row["difference"] < 0 else "recent average"
    results["per_group"] = groups
    frame = pd.DataFrame(groups)
    results["per_group_summary"] = {
        "model_wins": int((frame.winner == "model").sum()),
        "spearman_abs_drift_vs_difference": float(frame.drift_sd.abs().corr(frame.difference, method="spearman")),
        "spearman_test_sd_vs_baseline_mse": float(frame.test_sd.corr(frame.baseline_mse, method="spearman")),
        "spearman_abs_bias_vs_model_mse": float(frame.model_bias.abs().corr(frame.model_mse, method="spearman")),
    }

    baselines = classical_baselines(data, train, test)
    table = {"random_forest_core": metrics(test.LFPR, test_pred)}
    for name, values in baselines.items():
        table[name] = metrics(test.LFPR, values)
        pr = per_round_losses(test, test.LFPR, test_pred, values)
        table[name]["dm_p_vs_model"] = diebold_mariano(pr.model, pr.baseline)["p_value"]
        table[name]["dm_stat_vs_model"] = diebold_mariano(pr.model, pr.baseline)["statistic"]
    results["classical_baselines"] = table

    variants = {}
    specs = {
        "core": (CORE, None),
        "core_history": (CORE + HISTORY, None),
        "core_history_cross": (CORE + HISTORY + CROSS, None),
        "correction_history_cross": (CORE + HISTORY + CROSS, "rm3"),
    }
    data_regime = data.assign(PrevRegime=regime_feature(data, np.arange(0, LAST_TRAIN_ROUND + 1)))
    usable_r = data_regime[data_regime.round_id >= 2].reset_index(drop=True)
    train_r = usable_r[usable_r.round_id <= LAST_TRAIN_ROUND]
    test_r = usable_r[usable_r.round_id > LAST_TRAIN_ROUND]
    for name, (numeric, offset) in specs.items():
        target = train.LFPR - (train[offset] if offset else 0)
        model = pipeline(numeric).fit(train[CATEGORICAL + numeric], target)
        pred = model.predict(test[CATEGORICAL + numeric]) + (test[offset].to_numpy() if offset else 0)
        pr = per_round_losses(test, test.LFPR, pred, test.rm3)
        dm = diebold_mariano(pr.model, pr.baseline)
        cuts = []
        for cut in CUT_ROUNDS:
            past = usable[usable.round_id <= cut]
            ahead = usable[(usable.round_id > cut) & (usable.round_id <= cut + 10)]
            m = pipeline(numeric).fit(past[CATEGORICAL + numeric], past.LFPR - (past[offset] if offset else 0))
            pa = m.predict(ahead[CATEGORICAL + numeric]) + (ahead[offset].to_numpy() if offset else 0)
            cuts.append((mean_squared_error(ahead.LFPR, pa), mean_squared_error(ahead.LFPR, ahead.rm3)))
        cuts = np.array(cuts)
        variants[name] = {**metrics(test.LFPR, pred), "dm_stat_vs_recent_average": dm["statistic"],
                          "dm_p_vs_recent_average": dm["p_value"], "backtest_mean_mse": float(cuts[:, 0].mean()),
                          "backtest_wins_vs_recent_average": int((cuts[:, 0] < cuts[:, 1]).sum())}
    regime_cat = CATEGORICAL + ["PrevRegime"]
    for name, numeric in [("core_regime", CORE), ("core_history_regime", CORE + HISTORY)]:
        model = pipeline(numeric, categorical=regime_cat).fit(train_r[regime_cat + numeric], train_r.LFPR)
        pred = model.predict(test_r[regime_cat + numeric])
        pr = per_round_losses(test_r, test_r.LFPR, pred, test_r.rm3)
        dm = diebold_mariano(pr.model, pr.baseline)
        variants[name] = {**metrics(test_r.LFPR, pred), "dm_stat_vs_recent_average": dm["statistic"],
                          "dm_p_vs_recent_average": dm["p_value"]}
    results["feature_variants"] = variants

    calibration_ids = round_splits(train)[-1]
    fit = train[train.round_id.isin(calibration_ids[0])]
    check = train[train.round_id.isin(calibration_ids[1])]
    residual = np.abs(check.LFPR - clone(final).fit(fit[CATEGORICAL + CORE], fit.LFPR).predict(check[CATEGORICAL + CORE]))
    conformal = {}
    for level in [0.8, 0.9, 0.95]:
        n = len(residual)
        q = float(np.quantile(residual, min(1.0, np.ceil((n + 1) * level) / n), method="higher"))
        covered = np.abs(test.LFPR - test_pred) <= q
        conformal[str(level)] = {"half_width": q, "test_coverage": float(covered.mean()),
                                 "calibration_rows": int(n)}
    results["conformal"] = conformal

    OUT_PATH.write_text(json.dumps(results, indent=2, default=float))
    report(results)


def report(r):
    print(f"final model test: {', '.join(f'{k} {v:.3f}' for k, v in r['final_model'].items())}")
    b = r["bootstrap_vs_recent_average"]
    print(f"\nbootstrap (model - recent average): {b['difference']:+.3f}  95% CI [{b['ci_low']:+.3f}, {b['ci_high']:+.3f}]  p~{b['p_value']:.3f}  ({b['reps']} reps, {b['rounds']} rounds)")
    for key in ["dm_round_level_vs_recent_average", "dm_row_level_lag5_normal", "dm_round_level_vs_previous_round",
                "dm_round_level_vs_group_average"]:
        d = r[key]
        print(f"{key:40s} DM {d['statistic']:+.3f}  p {d['p_value']:.4f}  n {d['n']} lag {d['lag']}")
    print("\nbacktest")
    print(pd.DataFrame(r["backtest"]).round(3).to_string(index=False))
    print(r["backtest_summary"])
    print("\ncv folds")
    print(pd.DataFrame(r["cv_folds"]).round(3).to_string(index=False))
    print("\ntest periods")
    print(pd.DataFrame(r["test_periods"]).round(3).to_string(index=False))
    print("\nper group")
    print(pd.DataFrame(r["per_group"]).round(3).to_string(index=False))
    print(r["per_group_summary"])
    print("\nclassical baselines")
    print(pd.DataFrame(r["classical_baselines"]).T.round(3).to_string())
    print("\nfeature variants")
    print(pd.DataFrame(r["feature_variants"]).T.round(3).to_string())
    print("\nconformal")
    print(pd.DataFrame(r["conformal"]).T.round(3).to_string())


if __name__ == "__main__":
    main()
