import sys
sys.path.insert(0, "/home/claude/paper")
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from core import *
import json
from scipy.stats import spearmanr
R = json.load(open('/home/claude/repo/docs/revision_results.json'))

plt.rcParams.update({
    "font.family": "Liberation Serif",
    "font.size": 8,
    "axes.titlesize": 8,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.03,
})
MALE, FEMALE, INK, GREY = "#1b5e9e", "#c2185b", "#222222", "#8a8a8a"
W = 7.16

data, usable, train, test = load()
model = make_model().fit(train[CATEGORICAL + CORE], train.LFPR)
pred = model.predict(test[CATEGORICAL + CORE])
test = test.assign(pred=pred, err=pred - test.LFPR)
test["month"] = test.Date.dt.strftime("%Y-%m")
print("repro test MSE", round(float((test.err ** 2).mean()), 3))
rm = (test.err ** 2).groupby(test.month).mean()
print("worst rounds", rm.sort_values(ascending=False).head(5).round(2).to_dict())
print("by group", (test.err ** 2).groupby(test.Group).mean().round(2).to_dict())
share = (test.err.groupby(test.round_id).mean() ** 2).sum() * 12 / (test.err ** 2).sum()
print("common-round share of squared error", round(float(share), 3))

def label(ax, text):
    ax.text(0.0, 1.04, text, transform=ax.transAxes, fontsize=8, fontweight="bold", va="bottom")

fig, axes = plt.subplots(1, 3, figsize=(W, 2.35), gridspec_kw={"width_ratios": [1, 1, 1.05]})
ax = axes[0]
bins = np.linspace(15, 100, 30)
ax.hist(data[data.Sex == "Male"].LFPR, bins=bins, color=MALE, alpha=0.75, label="Male")
ax.hist(data[data.Sex == "Female"].LFPR, bins=bins, color=FEMALE, alpha=0.65, hatch="////", edgecolor="white", linewidth=0.3, label="Female")
ax.set_xlabel("LFPR (percent)")
ax.set_ylabel("Number of rows")
ax.legend(frameon=False, loc="upper left")
label(ax, "(a) Target distribution")
ax = axes[1]
profile = data.pivot_table(index="AgeGroup", columns="Sex", values="LFPR").loc[AGE_ORDER]
x = np.arange(len(AGE_ORDER))
ax.bar(x - 0.2, profile["Male"], 0.4, color=MALE, label="Male")
ax.bar(x + 0.2, profile["Female"], 0.4, color=FEMALE, hatch="////", edgecolor="white", linewidth=0.3, label="Female")
ax.set_xticks(x)
ax.set_xticklabels(AGE_ORDER, rotation=40, ha="right")
ax.set_xlabel("Age group")
ax.set_ylabel("Mean LFPR (percent)")
ax.set_ylim(0, 105)
label(ax, "(b) Age profile by sex")
ax = axes[2]
corr = pd.Series({
    "Group underemployment rate": 0.40, "Group unemployment rate": -0.28, "Age midpoint": -0.07,
    "Months since previous round": -0.04, "National unemployment": -0.02, "National underemployment": -0.01,
    "Calendar month": 0.02, "Year": 0.01, "Own previous LFPR": 0.99,
}).sort_values()
ax.barh(corr.index, corr.values, color=[GREY if v < 0 else INK for v in corr.values], height=0.65)
ax.axvline(0, color=INK, linewidth=0.6)
ax.set_xlabel("Correlation with LFPR")
ax.set_xlim(-0.6, 1.1)
for i, v in enumerate(corr.values):
    ax.text(v + (0.02 if v >= 0 else -0.02), i, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=6.5)
label(ax, "(c) Linear correlation")
fig.tight_layout(w_pad=1.2)
fig.savefig("figs/fig_eda.pdf")
plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(W, 2.5), sharey=True)
styles = {"15-24": ("-", "#0b3d91"), "25-34": ("--", "#d95f02"), "35-44": ("-.", "#1b9e77"),
          "45-54": (":", "#7570b3"), "55-64": ((0, (5, 1, 1, 1)), "#a6761d"), "65+": ((0, (1, 1)), "#444444")}
for ax, sex in zip(axes, ["Male", "Female"]):
    sub = data[data.Sex == sex]
    for age in AGE_ORDER:
        s = sub[sub.AgeGroup == age].sort_values("Date")
        ls, c = styles[age]
        ax.plot(s.Date, s.LFPR, linestyle=ls, color=c, linewidth=1.0, label=age)
    ax.axvspan(pd.Timestamp("2020-03-01"), pd.Timestamp("2021-12-31"), color="#bdbdbd", alpha=0.45, linewidth=0)
    ax.set_xlabel("Survey round")
    ax.set_title(sex, fontweight="bold", loc="left")
axes[0].set_ylabel("LFPR (percent)")
axes[0].legend(frameon=False, ncol=3, loc="lower left", title="Age group", title_fontsize=7)
axes[0].text(pd.Timestamp("2020-06-01"), 98.5, "COVID", fontsize=6.5, color="#555555", ha="center")
fig.tight_layout(w_pad=1.0)
fig.savefig("figs/fig_time.pdf")
plt.close(fig)

cb = R["classical_baselines"]
entries = [
    ("Random forest (tuned)", 3.23, "ml"), ("Gradient boosting", 4.73, "ml"), ("Decision tree", 5.25, "ml"),
    ("Neural network (MLP)", 6.81, "ml"), ("Linear regression", 30.09, "ml"),
    ("Last training mean (3)", cb["fixed_last3_mean"]["mse"], "fixed"), ("Holt damped, fixed", cb["fixed_holt_damped"]["mse"], "fixed"),
    ("Linear trend, fixed", cb["fixed_linear_trend"]["mse"], "fixed"), ("Last training value", cb["fixed_last_value"]["mse"], "fixed"),
    ("Group average", 27.32, "fixed"),
    ("Recent average (k = 3)", cb["rolling_recent_average_3"]["mse"], "rolling"), ("Holt damped, rolling", cb["rolling_holt_damped"]["mse"], "rolling"),
    ("Linear trend, rolling", cb["rolling_linear_trend_12"]["mse"], "rolling"), ("Seasonal naive", cb["rolling_seasonal_naive"]["mse"], "rolling"),
    ("Previous round", cb["rolling_previous_round"]["mse"], "rolling"),
]
entries = sorted(entries, key=lambda e: e[1], reverse=True)
colors = {"ml": INK, "fixed": "#6a8caf", "rolling": "#bdbdbd"}
hatches = {"ml": "", "fixed": "", "rolling": "////"}
fig, axes = plt.subplots(1, 2, figsize=(W, 3.0), gridspec_kw={"width_ratios": [1.05, 1]})
ax = axes[0]
yy = np.arange(len(entries))
for y, (n, v, k) in zip(yy, entries):
    ax.barh(y, v, color=colors[k], hatch=hatches[k], edgecolor="white", linewidth=0.3, height=0.66)
    ax.text(v * 1.05, y, f"{v:.2f}", va="center", fontsize=6.3)
ax.set_yticks(yy)
ax.set_yticklabels([e[0] for e in entries], fontsize=6.6)
ax.set_xscale("log")
ax.set_xlim(2, 80)
ax.set_xticks([3, 5, 10, 30])
ax.set_xticklabels(["3", "5", "10", "30"])
ax.minorticks_off()
ax.set_xlabel("Test MSE (log scale, lower is better)")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=INK, label="Machine learning"), Patch(color="#6a8caf", label="Rule, data to Jul 2024 only"),
                   Patch(facecolor="#bdbdbd", hatch="////", edgecolor="white", label="Rule, sees previous rounds")],
          frameon=False, loc="upper right", fontsize=6.3)
label(ax, "(a) Test set, 26 rounds")
ax = axes[1]
bt = R["backtest"]
cuts = [pd.Timestamp(c["cut_date"]).strftime("%b %Y") for c in bt]
mdl = [c["model_mse"] for c in bt]
lkp = [c["baseline_mse"] for c in bt]
x = np.arange(len(cuts))
ax.bar(x - 0.2, mdl, 0.4, color=INK, label="Random forest")
ax.bar(x + 0.2, lkp, 0.4, color=GREY, hatch="////", edgecolor="white", linewidth=0.3, label="Recent average (k = 3)")
ax.set_xticks(x)
ax.set_xticklabels(cuts, rotation=30, ha="right")
ax.set_ylabel("MSE on next 10 rounds")
ax.set_xlabel("Forecast origin (training ends)")
ax.legend(frameon=False)
label(ax, "(b) Seven forecast origins")
fig.tight_layout(w_pad=1.5)
fig.savefig("figs/fig_results.pdf")
plt.close(fig)

fig, axes = plt.subplots(1, 3, figsize=(W, 2.35), gridspec_kw={"width_ratios": [1, 1, 1.35]})
ax = axes[0]
mk = {"Male": ("o", MALE), "Female": ("s", FEMALE)}
for sex, (m, c) in mk.items():
    s = test[test.Sex == sex]
    ax.scatter(s.LFPR, s.pred, s=7, marker=m, color=c, alpha=0.65, linewidths=0, label=sex)
lo, hi = test.LFPR.min() - 2, test.LFPR.max() + 2
ax.plot([lo, hi], [lo, hi], color=INK, linewidth=0.7)
ax.set_xlabel("Actual LFPR (percent)")
ax.set_ylabel("Predicted LFPR (percent)")
ax.legend(frameon=False, loc="upper left")
label(ax, "(a) Actual vs predicted")
ax = axes[1]
pg = pd.DataFrame(R["per_group"])
short = [g.replace("Female ", "F ").replace("Male ", "M ") for g in pg.group]
yy = np.arange(len(pg))[::-1]
ax.barh(yy, pg.difference, color=[INK if d < 0 else "#bdbdbd" for d in pg.difference], height=0.62)
ax.axvline(0, color=INK, linewidth=0.6)
ax.set_yticks(yy)
ax.set_yticklabels(short, fontsize=6.5)
ax.set_xlabel("Model MSE minus recent-average MSE")
ax.text(0.02, 0.02, "left of 0: model better", transform=ax.transAxes, fontsize=6.2, color="#444444")
rho, pv = spearmanr(pg.drift_sd, pg.difference)
print("spearman drift vs diff", round(rho, 3), round(pv, 4))
label(ax, "(b) Per group, test set")
ax = axes[2]
mses = (test.err ** 2).groupby(test.Date).mean()
ax.plot(mses.index, mses.values, color=INK, marker="o", markersize=2.5, linewidth=0.9, label="Round MSE")
ax.axhline(6.45, color=FEMALE, linestyle="--", linewidth=0.9, label="Alert line (2 x test MSE)")
worst = mses.idxmax()
ax.annotate("Jul 2025", (worst, mses.max()), textcoords="offset points", xytext=(5, -3), fontsize=6.5)
ax.set_xlabel("Survey round")
ax.set_ylabel("MSE")
ax.set_ylim(0, 19)
ax.set_ylim(0, 24)
ax.legend(frameon=False, loc="upper left", fontsize=6.3)
plt.setp(ax.get_xticklabels(), rotation=30, ha="right")
label(ax, "(c) Error in each new round")
fig.tight_layout(w_pad=1.2)
fig.savefig("figs/fig_error.pdf")
plt.close(fig)

profiles = data.pivot(index="round_id", columns="Group", values="LFPR")[GROUP_ORDER]
info = data.drop_duplicates("round_id").set_index("round_id")[["Date"]]
scaled = StandardScaler().fit_transform(profiles)
ks = list(range(2, 9))
inertia, sil = [], []
for k in ks:
    km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(scaled)
    inertia.append(km.inertia_)
    sil.append(silhouette_score(scaled, km.labels_))
print("inertia", np.round(inertia, 1))
print("silhouette", np.round(sil, 3))
km = KMeans(n_clusters=3, n_init=10, random_state=SEED).fit(scaled)
info["cluster"] = km.labels_
print("cluster sizes", info.cluster.value_counts().sort_index().to_dict())
print(profiles.groupby(info.cluster).mean().round(1).T)
era = info.Date.dt.year
print(pd.crosstab(info.cluster, pd.cut(era, [2004, 2015, 2020, 2030], labels=["2005-2015", "2016-2020", "2021+"])))
fig, axes = plt.subplots(1, 3, figsize=(W, 2.2), gridspec_kw={"width_ratios": [1, 1, 1.5]})
ax = axes[0]
ax.plot(ks, inertia, color=INK, marker="o", markersize=3, linewidth=0.9)
ax.set_xlabel("Number of clusters k")
ax.set_ylabel("Inertia")
label(ax, "(a) Elbow method")
ax = axes[1]
ax.plot(ks, sil, color=INK, marker="o", markersize=3, linewidth=0.9)
ax.axvline(3, color=GREY, linestyle="--", linewidth=0.8)
ax.set_xlabel("Number of clusters k")
ax.set_ylabel("Silhouette score")
label(ax, "(b) Silhouette score")
ax = axes[2]
first = info.groupby("cluster").Date.min().sort_values().index
rank = {c: i + 1 for i, c in enumerate(first)}
info["regime"] = info.cluster.map(rank)
shapes = {1: ("o", "#1b5e9e"), 2: ("s", "#c2185b"), 3: ("^", "#2e7d32")}
for r, (m, c) in shapes.items():
    s_ = info[info.regime == r]
    ax.scatter(s_.Date, [r] * len(s_), marker=m, color=c, s=10, linewidths=0, label=f"Cluster {r}")
print("rank", rank, info.regime.value_counts().sort_index().to_dict())
ax.set_yticks([1, 2, 3])
ax.set_ylim(0.4, 3.9)
ax.set_xlabel("Survey round")
ax.set_ylabel("Cluster")
ax.legend(frameon=False, loc="upper center", ncol=3, columnspacing=0.8, handletextpad=0.2)
label(ax, "(c) Cluster of each round")
fig.tight_layout(w_pad=1.2)
fig.savefig("figs/fig_cluster.pdf")
plt.close(fig)
