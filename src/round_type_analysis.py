import json

import numpy as np
import pandas as pd
from sklearn.base import clone

from revision_analysis import (CATEGORICAL, CORE, CUT_ROUNDS, DATA_PATH, GROUP_ORDER, LAST_TRAIN_ROUND, SEED,
                               add_cross_group, add_seasonal_naive, metrics, pipeline, round_splits)
from sklearn.metrics import mean_squared_error
from labor_data import DOCS_DIR
from significance import diebold_mariano, per_round_losses, round_bootstrap

OUT_PATH = DOCS_DIR / "round_type_results.json"
QUARTER_MONTHS = {1, 4, 7, 10}


def add_round_type(frame):
    frame = frame.copy()
    frame["RoundType"] = np.where(frame.MonthNum.isin(QUARTER_MONTHS), "Quarterly", "Monthly")
    frame["IsQuarterly"] = (frame.RoundType == "Quarterly").astype(int)
    return frame


def neighbour_gap(data):
    data = data.sort_values(["Group", "round_id"]).copy()
    data["neighbours"] = data.groupby("Group").LFPR.transform(lambda s: (s.shift(1) + s.shift(-1)) / 2)
    era = data[(data.MethodEra == "2021+") & data.neighbours.notna()].copy()
    era["gap"] = era.LFPR - era.neighbours
    rows = []
    for group in GROUP_ORDER:
        g = era[era.Group == group]
        q, m = g[g.RoundType == "Quarterly"].gap, g[g.RoundType == "Monthly"].gap
        rows.append({"group": group, "quarterly_gap_mean": float(q.mean()), "quarterly_gap_sd": float(q.std()),
                     "quarterly_rounds": int(len(q)), "monthly_gap_mean": float(m.mean()),
                     "quarterly_below_neighbours": int((q < 0).sum())})
    q_all = era[era.RoundType == "Quarterly"].gap
    m_all = era[era.RoundType == "Monthly"].gap
    return rows, {"quarterly_mean_gap": float(q_all.mean()), "monthly_mean_gap": float(m_all.mean()),
                  "quarterly_abs_gap": float(q_all.abs().mean()), "monthly_abs_gap": float(m_all.abs().mean()),
                  "groups_with_negative_quarterly_gap": int(sum(r["quarterly_gap_mean"] < 0 for r in rows))}


def type_adjusted_average(train, frame):
    era = train[train.MethodEra == "2021+"]
    offsets = (era.LFPR - era.rm3).groupby([era.Group, era.RoundType]).mean()
    keys = list(zip(frame.Group, frame.RoundType))
    shift = np.array([offsets.get(k, 0.0) for k in keys])
    return frame.rm3.to_numpy() + np.where(frame.MethodEra == "2021+", shift, 0.0)


def compare(test, pred, baseline):
    pr = per_round_losses(test, test.LFPR, pred, baseline)
    out = metrics(test.LFPR, pred)
    out["baseline_mse"] = float(pr.baseline.mean())
    out["dm"] = diebold_mariano(pr.model, pr.baseline)
    out["bootstrap"] = round_bootstrap(pr, reps=10000, seed=SEED)
    return out


def main():
    data = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    data = add_round_type(add_seasonal_naive(add_cross_group(data)))
    usable = data[data.round_id >= 2].reset_index(drop=True)
    train = usable[usable.round_id <= LAST_TRAIN_ROUND].reset_index(drop=True)
    test = usable[usable.round_id > LAST_TRAIN_ROUND].reset_index(drop=True)
    dates = data.drop_duplicates("round_id").set_index("round_id").Date
    results = {}

    rows, summary = neighbour_gap(data)
    results["neighbour_gap_by_group"] = rows
    results["neighbour_gap_summary"] = summary

    cat_flag = CATEGORICAL + ["RoundType"]
    core = pipeline(CORE).fit(train[CATEGORICAL + CORE], train.LFPR)
    core_pred = core.predict(test[CATEGORICAL + CORE])
    flag = pipeline(CORE, categorical=cat_flag).fit(train[cat_flag + CORE], train.LFPR)
    flag_pred = flag.predict(test[cat_flag + CORE])
    adjusted = type_adjusted_average(train, test)

    results["test"] = {
        "core_vs_recent_average": compare(test, core_pred, test.rm3),
        "flag_vs_recent_average": compare(test, flag_pred, test.rm3),
        "flag_vs_core": compare(test, flag_pred, core_pred),
        "flag_vs_type_adjusted_average": compare(test, flag_pred, adjusted),
        "type_adjusted_average": metrics(test.LFPR, adjusted),
        "type_adjusted_vs_recent_average": compare(test, adjusted, test.rm3),
    }

    by_type = []
    for kind in ["Quarterly", "Monthly"]:
        mask = (test.RoundType == kind).to_numpy()
        t = test[mask]
        by_type.append({"round_type": kind, "rounds": int(t.round_id.nunique()),
                        "core_mse": float(((t.LFPR - core_pred[mask]) ** 2).mean()),
                        "flag_mse": float(((t.LFPR - flag_pred[mask]) ** 2).mean()),
                        "recent_average_mse": float(((t.LFPR - t.rm3) ** 2).mean()),
                        "type_adjusted_mse": float(((t.LFPR - adjusted[mask]) ** 2).mean()),
                        "core_bias": float((core_pred[mask] - t.LFPR).mean()),
                        "flag_bias": float((flag_pred[mask] - t.LFPR).mean()),
                        "recent_average_bias": float((t.rm3 - t.LFPR).mean())})
    results["test_by_round_type"] = by_type

    rounds = []
    for rid, g in test.assign(core=core_pred, flag=flag_pred, adj=adjusted).groupby("round_id"):
        rounds.append({"round_id": int(rid), "date": str(dates[rid].date()), "type": g.RoundType.iloc[0],
                       "core_mse": float(((g.LFPR - g.core) ** 2).mean()), "flag_mse": float(((g.LFPR - g.flag) ** 2).mean()),
                       "recent_average_mse": float(((g.LFPR - g.rm3) ** 2).mean()),
                       "type_adjusted_mse": float(((g.LFPR - g.adj) ** 2).mean())})
    results["test_rounds"] = rounds

    groups = []
    for group in GROUP_ORDER:
        mask = (test.Group == group).to_numpy()
        g = test[mask]
        groups.append({"group": group, "core_mse": float(((g.LFPR - core_pred[mask]) ** 2).mean()),
                       "flag_mse": float(((g.LFPR - flag_pred[mask]) ** 2).mean()),
                       "recent_average_mse": float(((g.LFPR - g.rm3) ** 2).mean()),
                       "type_adjusted_mse": float(((g.LFPR - adjusted[mask]) ** 2).mean())})
    results["test_by_group"] = groups

    backtest = []
    for cut in CUT_ROUNDS:
        past = usable[usable.round_id <= cut]
        ahead = usable[(usable.round_id > cut) & (usable.round_id <= cut + 10)]
        p_core = clone(core).fit(past[CATEGORICAL + CORE], past.LFPR).predict(ahead[CATEGORICAL + CORE])
        p_flag = clone(flag).fit(past[cat_flag + CORE], past.LFPR).predict(ahead[cat_flag + CORE])
        p_adj = type_adjusted_average(past, ahead)
        backtest.append({"cut_round": cut, "cut_date": str(dates[cut].date()),
                         "core_mse": float(((ahead.LFPR - p_core) ** 2).mean()),
                         "flag_mse": float(((ahead.LFPR - p_flag) ** 2).mean()),
                         "recent_average_mse": float(((ahead.LFPR - ahead.rm3) ** 2).mean()),
                         "type_adjusted_mse": float(((ahead.LFPR - p_adj) ** 2).mean())})
    results["backtest"] = backtest
    frame = pd.DataFrame(backtest)
    results["backtest_summary"] = {c: float(frame[c].mean()) for c in ["core_mse", "flag_mse", "recent_average_mse", "type_adjusted_mse"]}
    results["backtest_summary"]["flag_beats_recent_average"] = int((frame.flag_mse < frame.recent_average_mse).sum())
    results["backtest_summary"]["adjusted_beats_recent_average"] = int((frame.type_adjusted_mse < frame.recent_average_mse).sum())

    folds = []
    for i, (fit_ids, check_ids) in enumerate(round_splits(train), 1):
        fit = train[train.round_id.isin(fit_ids)]
        check = train[train.round_id.isin(check_ids)]
        p_core = clone(core).fit(fit[CATEGORICAL + CORE], fit.LFPR).predict(check[CATEGORICAL + CORE])
        p_flag = clone(flag).fit(fit[cat_flag + CORE], fit.LFPR).predict(check[cat_flag + CORE])
        folds.append({"fold": i, "core_mse": mean_squared_error(check.LFPR, p_core), "flag_mse": mean_squared_error(check.LFPR, p_flag),
                      "recent_average_mse": mean_squared_error(check.LFPR, check.rm3)})
    results["cv_folds"] = folds
    results["cv_means"] = {c: float(pd.DataFrame(folds)[c].mean()) for c in ["core_mse", "flag_mse", "recent_average_mse"]}

    link = pd.DataFrame(rows).merge(pd.DataFrame(groups), on="group")
    link["abs_gap"] = link.quarterly_gap_mean.abs()
    link["flag_gain"] = link.core_mse - link.flag_mse
    results["gap_links"] = {"spearman_abs_gap_vs_recent_average_mse": float(link.abs_gap.corr(link.recent_average_mse, method="spearman")),
                            "spearman_abs_gap_vs_flag_gain": float(link.abs_gap.corr(link.flag_gain, method="spearman"))}

    OUT_PATH.write_text(json.dumps(results, indent=2, default=float))
    t = results["test"]
    print("gap summary", json.dumps(summary, indent=1))
    for k in ["core_vs_recent_average", "flag_vs_recent_average", "flag_vs_core", "flag_vs_type_adjusted_average", "type_adjusted_vs_recent_average"]:
        v = t[k]
        print(f"{k:34s} model {v['mse']:.3f} base {v['baseline_mse']:.3f} DM {v['dm']['statistic']:.2f} p {v['dm']['p_value']:.3f} CI {v['bootstrap']}")
    print("type adjusted", t["type_adjusted_average"])
    print(pd.DataFrame(by_type).round(2).to_string(index=False))
    print(pd.DataFrame(backtest).round(2).to_string(index=False))
    print(results["backtest_summary"])
    print(pd.DataFrame(groups).round(2).to_string(index=False))
    print(pd.DataFrame(folds).round(2).to_string(index=False), results["cv_means"], results["gap_links"])
    print(pd.DataFrame(rounds).sort_values("core_mse", ascending=False).head(5).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
