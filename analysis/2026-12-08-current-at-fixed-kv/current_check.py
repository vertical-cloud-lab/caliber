# Does the spectrum per nA per live second change with beam current at a fixed beam energy?
# Reads the 32 .msa files committed in vertical-cloud-lab/digital-alloy-lab@9ae2c34
# (preliminary-data/eds-standards-alsi10mg-utah/raw/{standards,unknowns}), flattened into one folder
# as standards__<name>.msa and unknowns__<name>.msa.
# Usage: python current_check.py <msa folder> <out folder>
import csv, glob, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1], sys.argv[2]
EV = 5.0  # eV per channel in every file; 4096 channels, so spectra stop at 20.475 keV
W = lambda y, a, b: y[int(a / EV):int(b / EV)].sum()

rows = []
for p in sorted(glob.glob(os.path.join(src, "*.msa"))):
    h, y = {}, []
    for line in open(p, errors="replace"):
        if line.startswith("#"):
            k, _, v = line.partition(":")
            h[k.strip("# ").split()[0]] = v.strip()
        elif line.strip():
            y.append(float(line.replace(",", " ").split()[1]))
    y = np.array(y)
    kv, na, lt = float(h["BEAMKV"]), float(h["PROBECUR"]), float(h["LIVETIME"])
    dose = na * lt
    e0 = kv * 1000
    bg = W(y, 2050, 2250) / 200  # continuum per eV between Si K and the 2.97 keV sum peak
    hi = min(0.95 * e0, 20475)
    # Duane-Hunt estimate: straight line through 100 eV bins from 0.70 E0 to E0 - 0.3 keV, extrapolated to zero
    dh = ""
    if e0 <= 20000:
        e = np.arange(0.70 * e0, e0 - 300, 100.0)
        c = np.array([W(y, a, a + 100) for a in e])
        m, b = np.polyfit(e + 50, c, 1, w=1 / np.sqrt(np.maximum(c, 1)))
        dh = round(-b / m / 1000, 2)
    rows.append(dict(
        spectrum=os.path.basename(p)[:-4].split("__")[1], kind=os.path.basename(p).split("__")[0],
        date=h["DATE"], kV=kv, nA=na, live_s=lt, amp_us=h["AmpTime"],
        kcps=round(y.sum() / lt / 1000, 1),
        total_per_nAs=round(y.sum() / dose),
        AlKa_per_nAs=round((W(y, 1380, 1640) - 260 * bg) / dose),
        SiKa_per_nAs=round((W(y, 1650, 1850) - 200 * bg) / dose),
        cont_near_E0_per_nAs=round(W(y, 0.70 * e0, hi) / dose, 1),
        duane_hunt_keV=dh))

with open(os.path.join(out, "current_check.csv"), "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=list(rows[0]))
    wr.writeheader()
    wr.writerows(sorted(rows, key=lambda r: (r["kind"], r["kV"], r["kcps"])))

# Figure: the AlSi10Mg spectra at each kV, relative to the lowest-count-rate spectrum at that kV
alloy = [r for r in rows if r["kind"] == "unknowns"]
stds = {r["kV"]: r["kcps"] for r in rows if r["kind"] == "standards" and r["spectrum"].startswith("Al_")}
kvs = [5.0, 10.0, 15.0, 20.0, 25.0]
col = dict(zip(kvs, ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]))  # ordinal blue ramp
ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": ink2, "axes.labelcolor": ink, "xtick.color": ink2, "ytick.color": ink2})
fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), sharex=True)
for ax, key, title in [(axes[0], "AlKa_per_nAs", "Al Kα per nA per live second"),
                       (axes[1], "cont_near_E0_per_nAs", "Continuum from 0.70 E₀ to 0.95 E₀, per nA per live second")]:
    for kv in kvs:
        s = sorted([r for r in alloy if r["kV"] == kv], key=lambda r: r["kcps"])
        x = [r["kcps"] for r in s]
        yv = [100 * (r[key] / s[0][key] - 1) for r in s]
        ax.plot(x, yv, "-", color=col[kv], lw=1.5, zorder=2)
        for r, xi, yi in zip(s, x, yv):
            filled = r["amp_us"].startswith("7.68")
            ax.plot(xi, yi, "o", ms=8, mec="white", mew=1.5, zorder=3, mfc=col[kv] if filled else "white")
            if not filled:
                ax.plot(xi, yi, "o", ms=6.5, mfc="white", mec=col[kv], mew=2, zorder=4)
        ax.annotate(f"{kv:.0f} kV", (x[-1], yv[-1]), xytext=(6, 0), textcoords="offset points", va="center", color=ink, fontsize=9)
    ax.axhline(0, color=ink2, lw=0.8, zorder=1)
    ax.set_xscale("log")
    ax.set_xlim(4, 600)
    ax.set_xticks([5, 10, 20, 50, 100, 200, 500], ["5", "10", "20", "50", "100", "200", "500"])
    ax.minorticks_off()
    ax.grid(True, color=grid, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("Count rate (thousand counts per live second)")
    ax.set_ylabel("Change from the slowest spectrum at that kV (%)")
    ax.set_title(title, color=ink, fontsize=10.5, loc="left")
axes[0].set_ylim(-19, 5)
for kv, x in stds.items():
    axes[0].plot(x, 3.6, "v", ms=8, color=col[kv], mec="white", mew=1, zorder=5)
h1 = plt.Line2D([], [], ls="", marker="o", ms=8, mfc=ink2, mec="white", label="amp time 7.68 µs")
h2 = plt.Line2D([], [], ls="", marker="o", ms=6.5, mfc="white", mec=ink2, mew=2, label="amp time 0.96 µs")
h3 = plt.Line2D([], [], ls="", marker="v", ms=8, color=ink2, mec="white", label="rate the Al standard was counted at (Nov 13)")
axes[0].legend(handles=[h3], loc="lower right", frameon=False, fontsize=9)
axes[1].legend(handles=[h1, h2], loc="upper left", frameon=False, fontsize=9)
fig.suptitle("AlSi10Mg, same sample, 5 to 25 kV: what changes when only the current (and so the count rate) goes up",
             x=0.01, ha="left", color=ink, fontsize=11.5)
fig.tight_layout()
fig.savefig(os.path.join(out, "current_check.png"), dpi=150)

# Second figure: DTSA-II analytical sum (Ronnie's results, digital-alloy-lab@9ae2c34 dtsa2-results.csv, given as a third
# argument) against how fast the alloy was counted relative to the Al standard at the same kV
if len(sys.argv) > 3:
    res = {r["run"]: r for r in csv.DictReader(open(sys.argv[3]))}
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.axhline(1, color=ink2, lw=0.8, zorder=1)
    ax.axvline(1, color=grid, lw=0.8, zorder=1)
    for r in alloy:
        q = res[r["spectrum"]]
        x = r["kcps"] / stds[r["kV"]]
        yv = float(q["analytical_sum"])
        filled = r["amp_us"].startswith("7.68")
        ax.plot(x, yv, "o", ms=9, mec="white", mew=1.5, zorder=3, mfc=col[r["kV"]] if filled else "white")
        if not filled:
            ax.plot(x, yv, "o", ms=7.5, mfc="white", mec=col[r["kV"]], mew=2, zorder=4)
        name = r["spectrum"].replace("sobol_exp_", "Sobol ").replace("trial", "trial ").replace("_1", "")
        ax.annotate(f"{name}, {r['kV']:.0f} kV", (x, yv), xytext=(7, 0), textcoords="offset points", va="center",
                    fontsize=8, color=ink2)
    ax.set_xscale("log")
    ax.set_xlim(0.02, 5)
    ax.set_xticks([0.03, 0.1, 0.3, 1, 3], ["0.03", "0.1", "0.3", "1", "3"])
    ax.minorticks_off()
    ax.grid(True, color=grid, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("AlSi10Mg count rate ÷ the Al standard's count rate at that kV")
    ax.set_ylabel("Analytical sum from DTSA-II")
    h1 = plt.Line2D([], [], ls="", marker="o", ms=9, mfc=ink2, mec="white", label="7.68 µs, like the standards")
    h2 = plt.Line2D([], [], ls="", marker="o", ms=7.5, mfc="white", mec=ink2, mew=2, label="0.96 µs (standards at 7.68 µs)")
    ax.legend(handles=[h1, h2], loc="upper right", frameon=False, fontsize=9)
    ax.set_title("Runs counted much slower than their standards sum well above 1", color=ink, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "sum_vs_rate.png"), dpi=150)
