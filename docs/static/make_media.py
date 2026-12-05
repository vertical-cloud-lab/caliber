# Rebuilds docs/static/images/ from figures committed on this repo's branches (pinned to a commit)
# and from photos attached to public issues. Run from the repo root after `git fetch origin`:
#   python docs/static/make_media.py
# Needs Pillow. Each entry: output name, source, crop box (left, top, right, bottom) or None, max width.
import io
import subprocess
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

OUT = Path("docs/static/images")
OUT.mkdir(parents=True, exist_ok=True)

SPECS = [
    # The first atomized bronze (NAB, C63000): DTSA-II quant and Monte Carlo, #27 / PR #28
    ("nab_spectrum.png", "git:33f00bd:analysis/2026-10-28-nab-c63000-eds/figures/summary.png", (0, 30, 1022, 595), 1022),
    ("nab_wt.png", "git:33f00bd:analysis/2026-10-28-nab-c63000-eds/figures/summary.png", (0, 597, 1690, 1118), 1690),
    # AlSi10Mg: the peak under 3 keV is a sum peak, #35
    ("sum_peak.png", "git:68baca1:analysis/2026-11-30-alsi10mg-3kev-peak/sum_peak_vs_count_rate.png", None, 1800),
    # Ronnie's sessions: eXSpy fit of the 19 Aug 5 kV spectrum (PR #11) and the beam-energy predictions (PR #13)
    ("pr11_fit.png", "git:30be1c0:scripts/eds_kfactor_quant.png", None, 1350),
    ("voltage_lines.png", "git:a68e0c6:scripts/eds_voltage_predictions.png", (0, 0, 1720, 583), 1720),
    # EBSD physics: EMsoft built from source (#9) and kinematical vs dynamical (PR #8)
    ("emsoft_ni.jpg", "git:00284ac:outputs/emsoft-run/ni_dynamical_master_pattern.png", None, 1639),
    ("kin_vs_dyn.jpg", "git:b48b27b:example/area2-results/master-pattern-comparison/kinematical_vs_dynamical_al.png", None, 1800),
    # The plan on a whiteboard (Ronnie and Xavier, committed to main in 46140a4)
    ("outline.jpg", "git:46140a4:CALIBER_Outline.jpg", (343, 1440, 1470, 2420), 1127),
    # Vacuum storage: the pump and gauge, #16 (comment 5670848233)
    ("vacuum_pump.jpg", "url:https://github.com/user-attachments/assets/a00386c0-b6e1-4b6b-af84-78a6847b0d76", (0, 0, 651, 790), 651),
]

for name, src, box, width in SPECS:
    kind, ref = src.split(":", 1)
    if kind == "git":
        data = subprocess.run(["git", "show", ref], check=True, capture_output=True).stdout
    else:
        data = urllib.request.urlopen(ref).read()
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(im, mask=im.split()[-1])
        im = bg
    im = im.convert("RGB")
    if box:
        im = im.crop(box)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    path = OUT / name
    if name.endswith(".png"):
        im.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE).save(path, optimize=True)
    else:
        im.save(path, quality=84, optimize=True, progressive=True)
    print(f"{path}  {im.width}x{im.height}  {path.stat().st_size // 1024} KB")
