# Plot the DTSA-II kV-window simulation: counting precision at 1M counts (top) and the spread of the XPP
# correction across mass-absorption-coefficient tables (bottom), per alloy and element, against beam energy.
# Usage: python plot_kv_window.py kv_window.csv kv_window.png [C65500|C95400|C90700]   (last panel: which second bronze)
import csv, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

src, out = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src)))
# One color per element across all panels; each panel's set passes the all-pairs colorblind check
COLORS = {"Mg": "#257de0", "Si": "#f47230", "Fe": "#00b894", "Mn": "#6a4ce2", "Al": "#008a17", "Ni": "#ec4647",
          "Sn": "#f2a600", "P": "#6a4ce2", "Pb": "#ee7fac"}
TEXT, TEXT2, GRID, BAND = "#191919", "#666666", "#e6e6e6", "#efefef"
panels = [  # alloy, title, elements, proposed kV range
    ("AlSi10Mg", "AlSi10Mg (Mg 0.2–0.45)", ["Mg", "Si"], (5, 10)),
    ("6063", "6063 (Mg 0.45–0.9, Si 0.2–0.6)", ["Mg", "Si", "Fe"], (5, 10)),
    ("4047", "4047 (Si 11–13, Fe ≤ 0.8)", ["Si", "Fe", "Mg"], (10, 15)),
    ("C63000", "C63000 NAB (Al 9–11, Ni, Fe)", ["Al", "Fe", "Ni"], (15, 20)),
    (sys.argv[3] if len(sys.argv) > 3 else "C65500", None, None, (15, 20)),
]
second = {"C65500": ("C65500 Si bronze, to buy (Si 2.8–3.8)", ["Si", "Fe", "Mn"]),
          "C95400": ("C95400 Al bronze, to buy (Al 10–11.5)", ["Al", "Fe", "Ni"]),
          "C90700": ("C90700 tin bronze (Sn ~11, P)", ["Sn", "P", "Pb"])}
a, _, _, rng = panels[-1]
panels[-1] = (a, second[a][0], second[a][1], rng)

plt.rcParams.update({"font.size": 9, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "font.family": "DejaVu Sans"})
fig, axes = plt.subplots(2, len(panels), figsize=(13.5, 6.2), sharex=True, sharey="row")
metrics = [("rel_sigma_pct_1M", "Counting precision at 1M counts\n(1σ, % of the element's value)", (0.1, 300)),
           ("zaf_spread_pct", "Spread of the XPP correction\nacross 4 MAC tables (%)", (0.01, 50))]
for c, (alloy, title, elms, (k0, k1)) in enumerate(panels):
    for r, (key, ylab, ylim) in enumerate(metrics):
        ax = axes[r, c]
        ax.axvspan(k0, k1, color=BAND, zorder=0, lw=0)
        if r == 0:
            ax.text((k0 + k1) / 2, ylim[1] * 0.62, "proposed", ha="center", va="top", fontsize=8, color=TEXT2)
            ax.set_title(title, fontsize=9, color=TEXT, loc="left")
        ends = []
        for el in elms:
            pts = [x for x in rows if x["alloy"] == alloy and x["element"] == el and x["line"] != "none" and x[key] not in ("", "nan")]
            pts = [p for p in pts if float(p[key]) > 0]
            if not pts:
                continue
            kv = [float(p["kV"]) for p in pts]
            val = [float(p[key]) for p in pts]
            main = {"Sn": " L", "Pb": " M"}.get(el, " K")  # the line normally used for this element
            is_l = [not p["line"].startswith(el + main) for p in pts]
            col = COLORS[el]
            # L-line points (a transition metal below its K edge) dashed and hollow, K lines solid
            for i in range(len(kv) - 1):
                ls = "--" if (is_l[i] or is_l[i + 1]) else "-"
                ax.plot(kv[i:i + 2], val[i:i + 2], ls=ls, color=col, lw=2, zorder=3, solid_capstyle="round")
            for x, y, l in zip(kv, val, is_l):
                ax.plot([x], [y], marker="o", ms=5.5, color=col, mfc="white" if l else col, mec=col, mew=1.5, zorder=4)
            ends.append([val[-1], el, kv[-1]])
        # direct labels at the line ends, nudged apart (in log space) where they would collide
        import math
        ends.sort()
        ys = [math.log10(v) for v, _, _ in ends]
        for i in range(1, len(ys)):
            if ys[i] - ys[i - 1] < 0.2:
                ys[i] = ys[i - 1] + 0.2
        for (v, el, x), y in zip(ends, ys):
            ax.annotate(el, (x, 10 ** y), xytext=(5, 0), textcoords="offset points", va="center", fontsize=8.5, color=TEXT)
        ax.set_yscale("log")
        ax.set_ylim(*ylim)
        ax.set_xlim(4, 27.5)
        ax.set_xticks([5, 10, 15, 20, 25])
        ax.grid(True, axis="y", color=GRID, lw=0.8, zorder=1)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        if c == 0:
            ax.set_ylabel(ylab, fontsize=8.5)
        if r == 1:
            ax.set_xlabel("Beam energy (kV)")
from matplotlib.lines import Line2D
handles = [Line2D([], [], color=COLORS[e], lw=2, marker="o", ms=5.5, label=e) for e in ["Mg", "Si", "Fe", "Al", "Ni"] + second[panels[-1][0]][1]]
seen, uniq = set(), []
for h in handles:
    if h.get_label() not in seen:
        seen.add(h.get_label()); uniq.append(h)
uniq.append(Line2D([], [], color=TEXT2, lw=2, ls="--", marker="o", ms=5.5, mfc="white", label="fallback line (main line not excited)"))
fig.legend(handles=uniq, loc="upper center", ncol=len(uniq), frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 1.0))
fig.text(0.01, 0.005, "DTSA-II analytical simulation (simulated, not measured): nominal compositions, EDAX Octane Plus model at 35° take-off, "
         "1 million counts per spectrum, standards as in #12 (MgO for Mg, pure elements otherwise). Gray band: proposed kV range.",
         fontsize=7.5, color=TEXT2)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig(out, dpi=150)
print("wrote", out)
