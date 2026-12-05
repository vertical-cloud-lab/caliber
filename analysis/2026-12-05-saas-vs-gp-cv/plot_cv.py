# Parity plots and summary metrics for the cv_*.csv files written by cv_saas_vs_gp.py
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

COLORS = {"GP": "#257de0", "SAAS": "#f47230"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT, "axes.edgecolor": TEXT2,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False})

rows = []
for n_inputs in (3, 2):
    for model in ("GP", "SAAS"):
        for refit in (0, 1):
            tag = f"{n_inputs}in_{model}_refit{refit}"
            d = pd.read_csv(f"cv_{tag}.csv")
            e = d.predicted - d.observed
            z = e / d.predicted_sd
            loo_mean = np.array([d.observed.drop(i).mean() for i in d.index])
            ls = json.load(open(f"lengthscales_{tag}.json"))
            rows.append({
                "inputs": n_inputs, "model": model, "cv": "refit per fold" if refit else "Ax default",
                "rmse": np.sqrt(np.mean(e ** 2)), "mae": np.mean(np.abs(e)),
                "spearman": stats.spearmanr(d.observed, d.predicted)[0],
                "pearson": stats.pearsonr(d.observed, d.predicted)[0],
                "coverage95": np.mean(np.abs(z) < 1.96),
                "nlpd": np.mean(0.5 * np.log(2 * np.pi * d.predicted_sd ** 2) + 0.5 * z ** 2),
                "rmse_predict_mean": np.sqrt(np.mean((loo_mean - d.observed) ** 2)),
                **{f"lengthscale_{k}": v for k, v in ls.items()},
            })
metrics = pd.DataFrame(rows)
metrics.round(3).to_csv("metrics.csv", index=False)
baseline = metrics.rmse_predict_mean.iloc[0]

# Figure 1: parity plots for the 3-input model (the Nov 23 setup)
fig, axes = plt.subplots(2, 2, figsize=(9, 8.6), sharex=True, sharey=True)
lim = (-4, 15)
for r, refit in enumerate((0, 1)):
    for c, model in enumerate(("GP", "SAAS")):
        ax = axes[r, c]
        d = pd.read_csv(f"cv_3in_{model}_refit{refit}.csv")
        m = metrics[(metrics.inputs == 3) & (metrics.model == model) & (metrics.cv == ("refit per fold" if refit else "Ax default"))].iloc[0]
        ax.plot(lim, lim, color=TEXT2, lw=1, ls=(0, (4, 3)), zorder=1)
        ax.errorbar(d.observed, d.predicted, yerr=1.96 * d.predicted_sd, fmt="none", ecolor=COLORS[model], alpha=0.35, lw=1.5, zorder=2)
        ax.scatter(d.observed, d.predicted, s=36, color=COLORS[model], edgecolor="white", linewidth=1, zorder=3)
        for _, p in d.iterrows():
            if p.trial in (11, 12, 13):
                ax.annotate(f"T{int(p.trial)}", (p.observed, p.predicted), xytext=(-24, 4) if p.trial == 12 else (5, -10), textcoords="offset points", fontsize=8, color=TEXT2)
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        ax.set_aspect("equal")
        ax.set_title(f"{model}, {'refit without the held-out trial' if refit else 'Ax default (as in the Nov 23 plot)'}", fontsize=10, loc="left")
        ax.text(0.03, 0.97, f"RMSE {m.rmse:.2f}  (predict the mean: {baseline:.2f})\nSpearman ρ {m.spearman:+.2f}\n95% interval covers {m.coverage95:.0%}",
                transform=ax.transAxes, va="top", fontsize=9, color=TEXT)
        if r == 1:
            ax.set_xlabel("Observed comp_error")
        if c == 0:
            ax.set_ylabel("Leave-one-out prediction")
fig.suptitle("Leave-one-out CV of comp_error, 17 AlSi10Mg trials, inputs: kV, nA, X-ray count\n"
             "Bars: 95% predictive interval (includes noise). Dashed: perfect prediction.", fontsize=11, x=0.02, ha="left")
fig.tight_layout()
fig.savefig("cv_parity.png", dpi=150)

# Figure 2: RMSE for every configuration against the predict-the-mean baseline
fig, ax = plt.subplots(figsize=(8, 3.6))
labels = []
for i, (n_inputs, cv) in enumerate([(3, "Ax default"), (3, "refit per fold"), (2, "Ax default"), (2, "refit per fold")]):
    labels.append(f"{n_inputs} inputs, {cv}")
    for j, model in enumerate(("GP", "SAAS")):
        m = metrics[(metrics.inputs == n_inputs) & (metrics.model == model) & (metrics.cv == cv)].iloc[0]
        y = i + (j - 0.5) * 0.3
        ax.plot([0, m.rmse], [y, y], color=COLORS[model], lw=2, solid_capstyle="round")
        ax.scatter(m.rmse, y, s=50, color=COLORS[model], edgecolor="white", linewidth=1.5, zorder=3, label=model if i == 0 else None)
        ax.text(m.rmse + 0.06, y, f"{m.rmse:.2f}", va="center", fontsize=9, color=TEXT)
ax.axvline(baseline, color=TEXT2, lw=1, ls=(0, (4, 3)))
ax.text(baseline + 0.05, -0.4, f"predict the mean: {baseline:.2f}", fontsize=9, color=TEXT2, va="center")
ax.set_yticks(range(4), labels)
ax.invert_yaxis()
ax.set_xlim(0, 3.9)
ax.set_ylim(3.8, -0.6)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Leave-one-out RMSE of comp_error (lower is better)")
ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.25), frameon=False)
ax.set_title("GP vs SAAS: leave-one-out RMSE, with and without the X-ray count as an input", fontsize=10, loc="left")
fig.tight_layout()
fig.savefig("cv_rmse.png", dpi=150)
print(metrics.round(2).to_string())
