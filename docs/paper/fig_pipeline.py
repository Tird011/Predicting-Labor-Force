import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "Liberation Serif", "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.03})
INK = "#222222"
stages = [
    ("1", "Problem definition", "Regression of LFPR\nTarget, metric: MSE", "Sec. I"),
    ("2", "Data collection", "PSA OpenSTAT, 7 tables\nCC BY, 132 rounds", "Sec. IV-A to C"),
    ("3", "Cleaning and\npreprocessing", "Wide to long, 1,584 rows\nNo missing, no duplicates", "Sec. V-A"),
    ("4", "Exploratory\ndata analysis", "7 charts with\ninterpretations", "Sec. V-C"),
    ("5", "Feature engineering\nand selection", "One-hot, scaling, lags,\nCV-chosen core set", "Sec. V-B"),
    ("6", "Model selection", "5 algorithms,\n3 baselines", "Sec. VI-A"),
    ("7", "Model training", "80/20 time split,\nno leakage", "Sec. VI-B"),
    ("8", "Evaluation\nand tuning", "Grid and Random Search,\nbacktest, error analysis", "Sec. VI-C, VII"),
    ("9", "Deployment", "FastAPI + Docker\nweb simulation", "Sec. VIII-A"),
    ("10", "Monitoring and\nmaintenance", "Alert line, drift,\nretraining triggers", "Sec. VIII-B"),
]
fig, ax = plt.subplots(figsize=(7.16, 3.05))
ax.set_xlim(0, 100)
ax.set_ylim(0, 44)
ax.axis("off")
bw, bh = 17.2, 15.2
xs = [2 + i * 19.2 for i in range(5)]
rows = {0: 25.5, 1: 3.0}
pos = {}
for i, st in enumerate(stages):
    r = 0 if i < 5 else 1
    x = xs[i] if r == 0 else xs[4 - (i - 5)]
    y = rows[r]
    pos[i] = (x, y)
    done = i < 8
    face = "#f2f2f2" if done else "white"
    ls = "-" if done else (0, (3, 2))
    ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0.0,rounding_size=1.2", fc=face, ec=INK, lw=0.9, ls=ls))
    ax.text(x + 1.2, y + bh - 1.2, st[0], fontsize=8.5, fontweight="bold", va="top", ha="left", color=INK)
    ax.text(x + bw / 2 + 1.4, y + bh - 1.4, st[1], fontsize=6.3, fontweight="bold", va="top", ha="center", color=INK, linespacing=0.98)
    ax.text(x + bw / 2, y + 4.9, st[2], fontsize=5.9, va="center", ha="center", color="#333333", linespacing=1.0)
    ax.text(x + bw / 2, y + 1.3, st[3], fontsize=5.9, va="center", ha="center", style="italic", color="#555555")

def arrow(p, q, rad=0.0, style="-|>", ls="-", color=INK):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=0.9, color=color, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))

for i in range(4):
    x, y = pos[i]
    arrow((x + bw, y + bh / 2), (pos[i + 1][0], y + bh / 2))
x, y = pos[4]
arrow((x + bw / 2, y), (pos[5][0] + bw / 2, pos[5][1] + bh))
for i in range(5, 9):
    arrow((pos[i][0], pos[i][1] + bh / 2), (pos[i + 1][0] + bw, pos[i + 1][1] + bh / 2))
x8, y8 = pos[7]
x4, y4 = pos[4]
arrow((x8 + 2.5, y8 + bh), (x4 + 2.5, y4), rad=0.0, ls=(0, (3, 2)))
ax.text(x8 + 3.5, 21.3, "refine features", fontsize=5.8, style="italic", ha="left", va="center", color="#444444")
x9, y9 = pos[9]
x2, y2 = pos[1]
arrow((x9 + bw / 2, y9 + bh), (x2 + bw / 2, y2), rad=0.0, ls=(0, (3, 2)))
ax.text(x9 + bw / 2 + 1.0, 21.3, "new PSA rounds", fontsize=5.8, style="italic", ha="left", va="center", color="#444444")
ax.text(0, 43.5, "Solid boxes: carried out and evidenced in the notebook. Dashed box: documented plan and web simulation. Dashed arrows: feedback loops.",
        fontsize=6.2, ha="left", va="top", color="#444444")
fig.savefig("figs/fig_pipeline.pdf")
