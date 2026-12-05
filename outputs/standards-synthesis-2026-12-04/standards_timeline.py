# Animated synthesis of the EDS-standards thread in caliber issue #12 (Sep 1 to Dec 5, 2026).
# Each step is a dated comment in the thread. Tiles show how far each element's standard has got;
# the chart shows the dead times logged for the Al, Si and MgO standards on Nov 11 and 13.
# Run: python standards_timeline.py  ->  writes standards_timeline.gif next to this file.
import io
import textwrap
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from PIL import Image

OUT = Path(__file__).with_name("standards_timeline.gif")

INK, INK2, GRID, AXIS, RING = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#f2a600"
STATUS = {  # tile fill, text ink, legend text (blue ordinal ramp, light to dark)
    "listed": ("#ffffff", INK, "On the list"),
    "candidate": ("#84b9f3", INK, "Source priced"),
    "chosen": ("#338ced", INK, "Route chosen"),
    "ordered": ("#1b64be", "#ffffff", "Ordered"),
    "inhand": ("#0e3d7e", "#ffffff", "In hand"),
    "measured": ("#0e3d7e", "#ffffff", "Measured, 5–25 kV"),
    "skip": ("#efefef", INK2, "Skipped"),
}
SERIES = {"Al": "#257de0", "Si": "#f47230", "MgO": "#00b894"}  # categorical slots 1-3

KV = [5, 10, 15, 20, 25]
DEAD = {  # dead time (%) logged in #12 on Nov 11 (MgO, Si) and Nov 13 (Al), at 3.2-4.1 nA
    "Al": [29, 67, 91.5, 96, 98.9],
    "Si": [25, 63, 90, 95, 98.7],
    "MgO": [32, 60, 79, 81, 86],
}
TARGET_NA = ["0.9", "0.3", "0.17", "0.13", "0.11 nA"]  # PR #43: current for about 10% dead time

SYMBOLS = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr "
    "Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu "
    "Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn"
).split()
POS = {}  # symbol -> (group column, display row); lanthanides on their own row under groups 3-17
for z, sym in enumerate(SYMBOLS, start=1):
    if z == 1:
        POS[sym] = (1, 1)
    elif z == 2:
        POS[sym] = (18, 1)
    elif z <= 4:
        POS[sym] = (z - 2, 2)
    elif z <= 10:
        POS[sym] = (z + 8, 2)
    elif z <= 12:
        POS[sym] = (z - 10, 3)
    elif z <= 18:
        POS[sym] = (z, 3)
    elif z <= 36:
        POS[sym] = (z - 18, 4)
    elif z <= 54:
        POS[sym] = (z - 36, 5)
    elif z <= 56:
        POS[sym] = (z - 54, 6)
    elif z <= 71:
        POS[sym] = (z - 54, 7.45)
    else:
        POS[sym] = (z - 68, 6)
CAMPAIGN = "Li Mg Al Si Sc Ti Cr Mn Fe Ni Cu Zn Zr Sn Ce Er".split()

STEPS = [
    dict(d=date(2026, 9, 1), head="16 elements to cover",
         body="Al plus the 15 alloying elements of the Al-alloy campaign (digital-alloy-lab issue 146).",
         set={**{e: ("listed", "") for e in CAMPAIGN}, "alloy": ("listed", "bulk value needed")}),
    dict(d=date(2026, 9, 1), head="Kurt J. Lesker pellets priced",
         body="13 of 16 sold at 99.9% or better, most for $38–82. Zr is Grade 702 (up to 4.5% Hf). "
              "EDS can't see Li, so it's skipped.",
         set={"Al": ("candidate", "$38"), "Mg": ("candidate", "$79"), "Si": ("candidate", "$44"),
              "Ti": ("candidate", "$57"), "Cr": ("candidate", "$45"), "Mn": ("candidate", "$51"),
              "Fe": ("candidate", "$58"), "Ni": ("candidate", "$67"), "Cu": ("candidate", "$41"),
              "Zn": ("candidate", "$47"), "Zr": ("candidate", "$50, Hf"), "Sn": ("candidate", "$82"),
              "Sc": ("candidate", "$435"), "Ce": ("candidate", "$525"), "Er": ("candidate", "$167"),
              "Li": ("skip", "skip")}),
    dict(d=date(2026, 9, 9), head="The powder order already covers 13",
         body="Plan: keep a pinch of each feedstock lot instead of buying standards. "
              "About $175–440 left to spend.",
         set={**{e: ("candidate", "feedstock") for e in "Mg Si Ti Cr Mn Fe Ni Cu Zn Sn Sc Er".split()},
              "Al": ("candidate", "4N Al?"), "Zr": ("candidate", "low-Hf?"), "Ce": ("candidate", "CeO₂?")}),
    dict(d=date(2026, 9, 9), head="Carbon-coated MgO for Mg",
         body="The coat adds a C peak but absorbs only about 1% of Mg Kα: enter it in DTSA-II. "
              "VP-SEM spectra can't be standards.",
         set={"Mg": ("chosen", "MgO"), "alloy": ("chosen", "ICP-MS value planned")}),
    dict(d=date(2026, 9, 15), head="Certify the printed coupon",
         body="Printing boils off 19–38% of the powder's Mg, so the ICP-MS value has to come "
              "from the printed part.",
         set={"alloy": ("chosen", "ICP-MS of the printed coupon")}),
    dict(d=date(2026, 9, 18), head="DTSA-II needs the real detector",
         body="The default Si(Li) put every peak at twice its energy. Define the EDAX Octane Plus, "
              "and enter AlSi10Mg by mass fraction.",
         set={}),
    dict(d=date(2026, 9, 21), head="HCl dissolves the Mg, not the Si",
         body="The digest left the eutectic Si as sludge. HF would drop out MgF₂: split the sample "
              "or add boric acid.",
         set={"alloy": ("chosen", "HCl digest: Mg yes, Si no")}),
    dict(d=date(2026, 9, 22), head="Al pellets arrive",
         body="KJLC 99.99% Al: the only standard to polish. The Si wafer keeps its factory face "
              "and the MgO cube gets cleaved.",
         set={"Al": ("inhand", "4N pellet"), "Si": ("ordered", "wafer"), "Mg": ("ordered", "MgO cube")}),
    dict(d=date(2026, 9, 29), head="MgO cube and Si wafer arrive",
         body="A stage bias can't replace the carbon coat. Counting plan: 8 areas × 1M counts.",
         set={"Si": ("inhand", "wafer"), "Mg": ("inhand", "MgO cube")}),
    dict(d=date(2026, 10, 9), head="MgO cleaves; pads ordered",
         body="Oct 7 failed (PR #20). Oct 9: the sharper end of the blade split off a slab. "
              "Oct 15: Allied Imperial pads ordered.",
         set={"Mg": ("inhand", "cleaved")}),
    dict(d=date(2026, 11, 11), head="MgO and Si measured, 5–25 kV",
         body="At 3.2–4.1 nA, dead time climbs to 86% (MgO) and 98.7% (Si) at 25 kV.",
         set={"Mg": ("measured", "MgO cube"), "Si": ("measured", "wafer")}, series=["Si", "MgO"]),
    dict(d=date(2026, 11, 13), head="Al measured, 5–25 kV",
         body="Dead time reaches 98.9%. Nov 16: quant works better with matching-kV spectra "
              "than with standard bundles.",
         set={"Al": ("measured", "4N pellet")}, series=["Al"]),
    dict(d=date(2026, 11, 28), head="No HF at BYU",
         body="Bulk Mg: Spark-OES or ICP-OES at an outside lab, HF only where it's routine. "
              "EPMA/WDS for local Mg.",
         set={"alloy": ("chosen", "no HF at BYU: get OES quotes")}),
    dict(d=date(2026, 12, 3), head="Solid pieces, not powder",
         body="Sc and Er as 10 mm metal cubes ($89, $36). Final polish: 1 µm diamond, which "
              "leaves only C. Sn: cold mount.",
         set={**{e: ("chosen", "pellet") for e in "Ti Cr Mn Fe Ni Cu Zn Sn".split()},
              "Zr": ("chosen", "KJLC 702"), "Sc": ("chosen", "cube"), "Er": ("chosen", "cube")}),
    dict(d=date(2026, 12, 3), head="Lower the current at high kV",
         body="PR #43: aim for about 10% dead time, 0.9 nA at 5 kV down to 0.11 nA at 25 kV, "
              "and re-collect.",
         set={}, target=True),
    dict(d=date(2026, 12, 4), head="CeO₂ for Ce, Zr 702 with its CoA",
         body="CeO₂ ($58) beats Ce metal. Enter Zr + Hf from KJLC's CoA. 3 µm diamond first "
              "for Cr, Mn, Ti, Zr and CeO₂.",
         set={"Ce": ("chosen", "CeO₂"), "Zr": ("chosen", "702+CoA")}),
    dict(d=date(2026, 12, 4), head="Standards ordered (ME 13821)",
         body="Pellets and pieces for the other 12. Still to buy: 3 µm diamond, more pads, "
              "a larger desiccator.",
         set={e: ("ordered", lab) for e, lab in [("Ti", "pellet"), ("Cr", "pellet"), ("Mn", "pellet"),
                                                 ("Fe", "pellet"), ("Ni", "pellet"), ("Cu", "pellet"),
                                                 ("Zn", "pellet"), ("Sn", "pellet"), ("Zr", "702+CoA"),
                                                 ("Sc", "cube"), ("Er", "cube"), ("Ce", "CeO₂")]}),
    dict(d=date(2026, 12, 4), head="A bigger desiccator for $159",
         body="BVV's 3-gallon steel chamber with a glass lid fits four 100 mm holders per layer. "
              "Print a shelf rack and leak-test it on arrival.",
         set={}),
    dict(d=date(2026, 12, 5), head="Backfill with N₂, then leave a vacuum",
         body="Two pump-and-fill cycles, then about −5 inHg. Air leaks in 3–5× slower, and a failed "
              "seal leaves 80% dry N₂. Cyclic pumping can wait.",
         set={}),
    dict(d=date(2026, 12, 5), head="Where it stands",
         body="3 measured, 12 on order, Li skipped. Not on ME 13821: 1\u00a0µm and 3\u00a0µm diamond, "
              "epoxy for the Sn, more pads, the desiccator and its N₂ line.",
         set={}),
]
D0 = STEPS[0]["d"]
DAYS = (STEPS[-1]["d"] - D0).days

# Frame list: a short slide of the date marker between dates, then a hold on each step.
frames = []  # (state, step index, series, target, marker day, ringed keys, duration ms)
state, series, target = {}, [], False
for i, s in enumerate(STEPS):
    day = (s["d"] - D0).days
    prev_day = (STEPS[i - 1]["d"] - D0).days if i else 0
    if day != prev_day:
        for k in range(1, 5):
            frames.append((dict(state), i - 1, list(series), target, prev_day + (day - prev_day) * k / 5, set(), 70))
    rings = {key for key, v in s["set"].items() if state.get(key) != v}
    state.update(s["set"])
    series += s.get("series", [])
    target = target or s.get("target", False)
    hold = 8000 if i == len(STEPS) - 1 else 1600 + 16 * len(s["head"] + s["body"])
    frames.append((dict(state), i, list(series), target, day, rings, hold))

images, durations = [], []
for state, i, series, target, day, rings, ms in frames:
    s = STEPS[i]
    fig = plt.figure(figsize=(11, 8), dpi=100, facecolor="white")
    fig.text(0.02, 0.97, "EDS standards for the Al-alloy campaign", fontsize=17, weight="bold", color=INK, va="center")
    fig.text(0.02, 0.9375, "How caliber issue #12 went from an element list to an order, Sep 1 to Dec 5, 2026. "
             "Tile color: how far each element's standard has got.", fontsize=10, color=INK2, va="center")

    # Periodic table
    ax = fig.add_axes([0.02, 0.3775, 0.96, 0.54])
    ax.set_xlim(0.45, 18.55)
    ax.set_ylim(7.95, 0.5)
    ax.axis("off")
    for sym, (c, r) in POS.items():
        if sym not in CAMPAIGN:
            ax.add_patch(FancyBboxPatch((c - 0.44, r - 0.44), 0.88, 0.88, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc="#f9f9f9", ec=GRID, lw=0.8))
            ax.text(c, r, sym, ha="center", va="center", fontsize=9.5, color=AXIS)
    ax.add_patch(FancyBboxPatch((2.56, 5.56), 0.88, 0.88, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="#f9f9f9", ec=GRID, lw=0.8))
    ax.text(3, 6, "57–71", ha="center", va="center", fontsize=8, color=AXIS)
    for sym in CAMPAIGN:
        c, r = POS[sym]
        st, label = state.get(sym, ("listed", ""))
        fc, ink, _ = STATUS[st]
        ax.add_patch(FancyBboxPatch((c - 0.44, r - 0.44), 0.88, 0.88, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc=fc, ec={"listed": INK, "skip": AXIS}.get(st, fc), lw=1.2,
                                    hatch="////" if st == "skip" else None))
        ax.text(c, r - 0.1, sym, ha="center", va="center", fontsize=14, weight="bold", color=ink)
        ax.text(c, r + 0.27, label, ha="center", va="center", fontsize=7, color=ink)
        if st == "measured":
            ax.text(c + 0.29, r - 0.29, "✓", ha="center", va="center", fontsize=9, weight="bold", color="#ffffff")
        if sym in rings:
            ax.add_patch(FancyBboxPatch((c - 0.5, r - 0.5), 1.0, 1.0, boxstyle="round,pad=0,rounding_size=0.1",
                                        fill=False, ec=RING, lw=3))

    # AlSi10Mg bulk-composition tile, in the empty top row
    st, label = state.get("alloy", ("listed", ""))
    fc, ink, _ = STATUS[st]
    ax.add_patch(FancyBboxPatch((12.56, 0.56), 4.88, 0.88, boxstyle="round,pad=0,rounding_size=0.06",
                                fc=fc, ec=INK if st == "listed" else fc, lw=1.2))
    ax.text(12.72, 0.82, "AlSi10Mg bulk value (alloy standard)", va="center", fontsize=9.5, weight="bold", color=ink)
    ax.text(12.72, 1.16, label, va="center", fontsize=9, color=ink)
    if "alloy" in rings:
        ax.add_patch(FancyBboxPatch((12.5, 0.5), 5.0, 1.0, boxstyle="round,pad=0,rounding_size=0.1",
                                    fill=False, ec=RING, lw=3))

    # Current step, in the gap above the transition metals
    ax.text(2.62, 0.62, f"{s['d']:%b} {s['d'].day}, 2026   ·   step {i + 1} of {len(STEPS)}",
            fontsize=10.5, color=INK2, va="top")
    ax.text(2.62, 1.02, s["head"], fontsize=17, weight="bold", color=INK, va="top")
    ax.text(2.62, 1.66, textwrap.fill(s["body"], 66, break_on_hyphens=False), fontsize=11.5, color=INK, va="top", linespacing=1.45)

    # Legend (positions in pixels along the row)
    lg = fig.add_axes([0.02, 0.339, 0.96, 0.035])
    lg.set_xlim(0, 1056)
    lg.set_ylim(0, 1)
    lg.axis("off")
    x = 0
    for key in ["listed", "candidate", "chosen", "ordered", "inhand", "measured", "skip", "ring"]:
        fc, ink, name = STATUS[key] if key != "ring" else ("none", INK, "Just changed")
        lg.add_patch(Rectangle((x, 0.15), 17, 0.7, fc=fc, lw=2.5 if key == "ring" else 1,
                               ec={"listed": INK, "skip": AXIS, "ring": RING}.get(key, fc),
                               hatch="////" if key == "skip" else None))
        if key == "measured":
            lg.text(x + 8.5, 0.5, "✓", ha="center", va="center", fontsize=8, weight="bold", color="#ffffff")
        lg.text(x + 23, 0.5, name, va="center", fontsize=9, color=INK)
        x += 23 + 7.3 * len(name) + 22

    # Earlier steps
    fig.text(0.02, 0.3125, "Earlier steps", fontsize=10, weight="bold", color=INK2, va="center")
    for k, j in enumerate(range(i - 1, max(i - 6, -1), -1)):
        fig.text(0.02, 0.2775 - 0.0325 * k, f"{STEPS[j]['d']:%b} {STEPS[j]['d'].day}", fontsize=9.5, color=INK2, va="center")
        fig.text(0.075, 0.2775 - 0.0325 * k, STEPS[j]["head"], fontsize=9.5, color=INK2, va="center")

    # Dead-time chart; the key on the right doubles as the 25 kV value of each line
    fig.text(0.585, 0.3125, "Dead time of the measured standards", fontsize=10, weight="bold", color=INK2, va="center")
    fig.text(0.585, 0.287, "% by beam energy (kV), logged at 3.2–4.1 nA", fontsize=8.5, color=INK2, va="center")
    if target:
        fig.text(0.585, 0.264, "Dashed: 10% target. Under it: the current that gets there (PR #43)",
                 fontsize=8.5, color=INK2, va="center")
    ch = fig.add_axes([0.61, 0.098, 0.27, 0.142])
    ch.set_xlim(3.8, 26.2)
    ch.set_ylim(-18, 108)
    ch.set_xticks(KV)
    ch.set_yticks([0, 50, 100])
    ch.tick_params(colors=INK2, labelsize=8.5, length=2)
    ch.grid(axis="y", color=GRID, lw=0.8)
    ch.set_axisbelow(True)
    for side in ["top", "right"]:
        ch.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ch.spines[side].set_color(AXIS)
    if not series:
        ch.text(15, 50, "No standards measured yet", ha="center", va="center", fontsize=9.5, color=INK2)
    for k, name in enumerate(["Al", "Si", "MgO"]):
        if name not in series:
            continue
        ch.plot(KV, DEAD[name], color=SERIES[name], lw=2, marker="o", ms=6, mec="white", mew=1.2, zorder=3)
        fig.lines.append(plt.Line2D([0.895, 0.915], [0.2 - 0.034 * k] * 2, color=SERIES[name], lw=2,
                                    marker="o", ms=6, mec="white", mew=1.2, markevery=[1], transform=fig.transFigure))
        fig.text(0.922, 0.2 - 0.034 * k, f"{name}  {DEAD[name][-1]:g}%", va="center", fontsize=9, color=INK)
    if series:
        fig.text(0.895, 0.232, "at 25 kV", fontsize=8.5, color=INK2, va="center")
    if target:
        ch.axhline(10, color=INK, lw=1.2, ls=(0, (4, 3)), zorder=2)
        ch.text(26.1, 13, "10%", ha="right", va="bottom", fontsize=8.5, color=INK)
        for kv, na in zip(KV, TARGET_NA):
            ch.text(kv, -6, na, ha="center", va="center", fontsize=8, color=INK)

    # Timeline
    tl = fig.add_axes([0.03, 0.006, 0.94, 0.05])
    tl.set_xlim(-2, DAYS + 2)
    tl.set_ylim(0, 1)
    tl.axis("off")
    tl.plot([0, DAYS], [0.68, 0.68], color=AXIS, lw=2, solid_capstyle="round", zorder=1)
    for m, d0 in [("Sep", date(2026, 9, 1)), ("Oct", date(2026, 10, 1)), ("Nov", date(2026, 11, 1)), ("Dec", date(2026, 12, 1))]:
        tl.text((d0 - D0).days, 0.12, m, ha="left", va="center", fontsize=9, color=INK2)
    for st_ in STEPS:
        dd = (st_["d"] - D0).days
        tl.plot(dd, 0.68, "o", ms=5.5, mfc=INK2 if dd <= day else "white", mec=INK2 if dd <= day else AXIS, mew=1.2, zorder=2)
    tl.plot(day, 0.68, "o", ms=12, mfc=INK, mec="white", mew=2, zorder=3)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100, facecolor="white")
    plt.close(fig)
    images.append(Image.open(buf).convert("RGB"))
    durations.append(ms)

# One shared palette, so unchanged areas stay identical and only the changed box is stored per frame.
# The palette starts with the exact chart colors; the rest comes from the rendered frames.
holds = [im for im, ms in zip(images, durations) if ms > 70]
montage = Image.new("RGB", (holds[0].width, holds[0].height * len(holds)))
for k, im in enumerate(holds):
    montage.paste(im, (0, k * im.height))
keys = list(dict.fromkeys(
    tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))
    for h in ["#ffffff", INK, INK2, GRID, AXIS, RING, "#f9f9f9", *[v[0] for v in STATUS.values()], *SERIES.values()]
))
rest = montage.quantize(colors=256 - len(keys), method=Image.Quantize.MEDIANCUT).getpalette()[: 3 * (256 - len(keys))]
palette = Image.new("P", (1, 1))
palette.putpalette([c for rgb in keys for c in rgb] + rest)
frames_p = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in images]
frames_p[0].save(OUT, save_all=True, append_images=frames_p[1:], duration=durations, loop=0)
print(OUT, len(frames_p), "frames,", round(sum(durations) / 1000), "s,", round(OUT.stat().st_size / 1e6, 2), "MB")
