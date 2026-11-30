# Fits the peak just under 3 keV (and the matching 2x-energy peaks in the Si and MgO standards)
# in every .msa attached to issues #12 and #35, and plots how it scales with count rate.
# Usage: python sum_peak.py <dir with the unzipped attachments> <output dir>
import csv, glob, os, sys
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

root, out = sys.argv[1], sys.argv[2]
files = sorted(glob.glob(os.path.join(root, "**", "*.msa"), recursive=True))
files = [f for f in files if "real.sample-selected.1/" not in f and "Trials6_14/" not in f]  # duplicates


def read(f):
    h, y = {}, []
    for line in open(f, errors="ignore"):
        if line.startswith("#"):
            k, _, v = line[1:].partition(":")
            h[k.strip()] = v.strip()
        elif line.strip():
            y.append(float(line.split(",")[-1]))
    y = np.array(y)
    return h, float(h.get("OFFSET", 0)) + float(h["XPERCHAN"]) * np.arange(len(y)), y


def g(x, a, mu, s):
    return a * np.exp(-0.5 * ((x - mu) / s) ** 2)


def fit_peak(e, y, lo, hi, mu0, extra=()):
    """Linear background + Gaussian (+ Gaussians near `extra` energies). Returns counts, error, centroid, its error."""
    m = (e >= lo) & (e <= hi)
    x, c = e[m], y[m]

    def model(x, b0, b1, a, mu, s, *p):
        o = b0 + b1 * (x - lo) + g(x, a, mu, s)
        for i, mu_e in enumerate(extra):
            o = o + g(x, p[2 * i], p[2 * i + 1], s * np.sqrt(mu_e / mu))
        return o

    p0 = [max(c[:5].mean(), 1), 0, max(c.max() - c[:5].mean(), 1), mu0, 45]
    for mu_e in extra:
        p0 += [max(c.max() / 5, 1), mu_e]
    p, cov = curve_fit(model, x, c, p0=p0, sigma=np.sqrt(np.maximum(c, 1)), absolute_sigma=True, maxfev=20000)
    k = abs(p[4]) * np.sqrt(2 * np.pi) / (e[1] - e[0])
    return p[2] * k, np.sqrt(cov[2, 2]) * k, p[3], np.sqrt(cov[3, 3])


# parent line window, 2x-energy window, extra peaks in the 2x window
windows = {"Al std": ((1380, 1600, 1487), (2760, 3330, 2970), ()),
           "AlSi10Mg": ((1380, 1600, 1487), (2760, 3330, 2970), (3227,)),  # Al+Si sum at 3.227 keV
           "Si std": ((1640, 1840, 1740), (3250, 3700, 3480), ()),
           "MgO std": ((1150, 1360, 1254), (2300, 2720, 2508), ())}
rows, spectra = [], {}
for f in files:
    h, e, y = read(f)
    kind = ("Al std" if "Al standard" in f else "Si std" if "Si standards" in f
            else "MgO std" if "MgO" in f else "AlSi10Mg")
    name = os.path.basename(f)[:-4]
    lt = float(h["LIVETIME  -s"])
    pw, sw, extra = windows[kind]
    par = fit_peak(e, y, *pw)
    sp = fit_peak(e, y, *sw, extra)
    rows.append(dict(kind=kind, name=name, kV=float(h["BEAMKV   -kV"]), nA=float(h["PROBECUR -nA"]),
                     amp_time_us=float(h.get("#AmpTime (usec)", "nan")), live_s=lt,
                     kcps=y.sum() / lt / 1e3, parent_eV=par[2], peak_eV=sp[2], peak_eV_err=sp[3],
                     peak_counts=sp[0], peak_counts_err=sp[1],
                     ratio_pct=100 * sp[0] / par[0], ratio_err_pct=100 * sp[1] / par[0]))
    spectra[name] = (e, y, par[0])

with open(os.path.join(out, "sum_peak_fits.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    for r in sorted(rows, key=lambda r: (r["kind"], r["kV"], r["kcps"])):
        w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})

# ---- figure
ink, ink2, grid = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": ink2, "axes.labelcolor": ink, "xtick.color": ink2,
                     "ytick.color": ink2, "axes.spines.top": False, "axes.spines.right": False})
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)

# (a) same sample, same 25 kV, three count rates (all 7.68 us amp time)
ramp = ["#84b9f3", "#257de0", "#0e3d7e"]
for (name, label), col in zip([("trial17_1", "7 kcps"), ("sobol_exp_6_1", "32 kcps"),
                               ("sobol_exp_4_1", "238 kcps")], ramp):
    e, y, al = spectra[name]
    m = (e >= 2600) & (e <= 3500)
    a.plot(e[m] / 1e3, 1e3 * y[m] / al, color=col, lw=2, label=f"AlSi10Mg, 25 kV, {label}")
for x, lab, ls, ha in [(2.957, "Ar Kα 2.957", (0, (3, 2)), "right"), (2.973, "2 × Al Kα 2.973", "-", "left"),
                       (3.227, "Al Kα + Si Kα 3.227", "-", "left")]:
    a.axvline(x, color=ink2, lw=0.8, ls=ls, zorder=0)
    a.text(x + (0.006 if ha == "left" else -0.006), 0.97, lab, transform=a.get_xaxis_transform(),
           ha=ha, va="top", color=ink2, fontsize=8.5)
a.set_xlim(2.6, 3.5)
a.set_ylim(0, 1.25 * a.get_ylim()[1])
a.set_xlabel("Energy (keV)")
a.set_ylabel("Counts per 5 eV channel\nper 1000 Al Kα counts")
a.set_title("Same sample and kV: the peak grows with count rate", loc="left", color=ink, fontsize=11)
a.grid(axis="y", color=grid, lw=0.8)
a.legend(frameon=False, loc="center right", fontsize=9, labelcolor=ink)

# (b) every spectrum: 2x-energy peak / parent line vs count rate
series = [("AlSi10Mg", "AlSi10Mg (2.97 keV ÷ Al Kα)", "#257de0", "o"),
          ("Al std", "99.99% Al standard (2.97 keV ÷ Al Kα)", "#f47230", "s"),
          ("Si std", "Si standard (3.48 keV ÷ Si Kα)", "#00b894", "^"),
          ("MgO std", "MgO standard (2.51 keV ÷ Mg Kα)", "#00b894", "D")]
for kind, label, col, mk in series:
    s = [r for r in rows if r["kind"] == kind]
    b.errorbar([r["kcps"] for r in s], [r["ratio_pct"] for r in s], yerr=[r["ratio_err_pct"] for r in s],
               fmt=mk, ms=8 if mk == "^" else 7, color=col, mec="white", mew=1.2, ecolor=col, elinewidth=1, label=label)
b.set_xlim(0, 300)
b.set_ylim(0, 4.2)
b.set_xlabel("Count rate (thousand counts per live second)")
b.set_ylabel("Peak at 2 × parent energy (% of parent)")
b.set_title("All 32 spectra: only count rate matters, not kV or sample", loc="left", color=ink, fontsize=11)
b.grid(color=grid, lw=0.8)
b.legend(frameon=False, loc="upper left", fontsize=9, labelcolor=ink)
fig.tight_layout()
fig.savefig(os.path.join(out, "sum_peak_vs_count_rate.png"), facecolor="white")
