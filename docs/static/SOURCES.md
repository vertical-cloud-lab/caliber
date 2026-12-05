# Sources for the project page

Every image on `docs/index.html` is a figure already committed to this repo, or a photo attached to one of its public issues. `make_media.py` rebuilds all of them (crops, resizes, PNG quantization) from the pinned commits and URLs below. Run it from the repo root after `git fetch origin`. Nothing comes from Box or from `agent-staging`, and there are no SEM images.

| Image | Source | Thread |
|---|---|---|
| `images/nab_spectrum.png` | Panel A of `analysis/2026-10-28-nab-c63000-eds/figures/summary.png` at [`33f00bd`](https://github.com/vertical-cloud-lab/caliber/blob/33f00bd/analysis/2026-10-28-nab-c63000-eds/figures/summary.png), title row cropped | #27, PR #28 |
| `images/nab_wt.png` | Bottom row (panel C) of the same figure | #27, PR #28 |
| `images/sum_peak.png` | `analysis/2026-11-30-alsi10mg-3kev-peak/sum_peak_vs_count_rate.png` at [`68baca1`](https://github.com/vertical-cloud-lab/caliber/blob/68baca1/analysis/2026-11-30-alsi10mg-3kev-peak/sum_peak_vs_count_rate.png) | #35 |
| `images/pr11_fit.png` | `scripts/eds_kfactor_quant.png` at [`30be1c0`](https://github.com/vertical-cloud-lab/caliber/blob/30be1c0/scripts/eds_kfactor_quant.png) | PR #11 |
| `images/voltage_lines.png` | `scripts/eds_voltage_predictions.png` at [`a68e0c6`](https://github.com/vertical-cloud-lab/caliber/blob/a68e0c6/scripts/eds_voltage_predictions.png) | PR #13 |
| `images/emsoft_ni.jpg` | `outputs/emsoft-run/ni_dynamical_master_pattern.png` at [`00284ac`](https://github.com/vertical-cloud-lab/caliber/blob/00284ac/outputs/emsoft-run/ni_dynamical_master_pattern.png) | #9 |
| `images/kin_vs_dyn.jpg` | `example/area2-results/master-pattern-comparison/kinematical_vs_dynamical_al.png` at [`b48b27b`](https://github.com/vertical-cloud-lab/caliber/blob/b48b27b/example/area2-results/master-pattern-comparison/kinematical_vs_dynamical_al.png) (simulated patterns only) | PR #8 |
| `images/outline.jpg` | Crop of `CALIBER_Outline.jpg` on `main`, added by Ronnie Guymon in [`46140a4`](https://github.com/vertical-cloud-lab/caliber/commit/46140a4) | |
| `images/vacuum_pump.jpg` | Photo in [#16, comment 5670848233](https://github.com/vertical-cloud-lab/caliber/issues/16#issuecomment-5670848233), bottom cropped | #16 |

## Videos

The page embeds YouTube's own player for each video (`www.youtube.com/embed/<id>`, `loading="lazy"`). Each was posted in a thread here, and YouTube's oEmbed endpoint reports each as embeddable.

| Video | Channel | Thread |
|---|---|---|
| [`DHEKKJsm1CE`](https://youtu.be/DHEKKJsm1CE) Running standardized quantitative analysis in DTSA-II (done wrong) | Vertical Cloud Lab - SOPs | [#35](https://github.com/vertical-cloud-lab/caliber/issues/35#issuecomment-6930725522) |
| [`bK6evWjg4cg`](https://youtu.be/bK6evWjg4cg) Running Standards-Based Quantitative analysis on DTSA-II | Vertical Cloud Lab - SOPs | [PR #43](https://github.com/vertical-cloud-lab/caliber/pull/43#issuecomment-7390763921) |
| [`c-_GZN0vRU8`](https://youtu.be/c-_GZN0vRU8) DTSA-II sobol sample quantification | BYU Vertical Cloud Lab | [#35](https://github.com/vertical-cloud-lab/caliber/issues/35#issuecomment-6968629581) |
| [`TNEI0Uvtbqg`](https://youtu.be/TNEI0Uvtbqg) MgO cube splitting fail | BYU Vertical Cloud Lab | [#12](https://github.com/vertical-cloud-lab/caliber/issues/12#issuecomment-6048122510) |
| [`NU8pUEqJcpE`](https://youtube.com/shorts/NU8pUEqJcpE) Cleaving MgO crystal for EDS standard use | BYU Vertical Cloud Lab | [#12](https://github.com/vertical-cloud-lab/caliber/issues/12#issuecomment-6090069989) |
| [`8SEC-Gz5nK4`](https://youtu.be/8SEC-Gz5nK4) Cleaning SEM stubs in ultrasonicator | Vertical Cloud Lab - SOPs | [PR #6](https://github.com/vertical-cloud-lab/caliber/pull/6#issuecomment-5839896448) |
| [`VJzVNY3x7Cs`](https://youtu.be/VJzVNY3x7Cs) Checking for oil in fumehood compressed air | Vertical Cloud Lab - SOPs | [PR #6](https://github.com/vertical-cloud-lab/caliber/pull/6#issuecomment-5839428405) |

## Numbers in the text

- **163 agent sessions, 139 started by Ronnie:** the agent's finished tracking comments in this repo's issues and pull requests up to 3 Dec 2026, by the user named in "finished @user's task" (139 Ronnie Guymon, 23 Sterling Baird, 1 Gage Erickson). Not counted: 13 runs that errored, 1 that never finished, and the run that made this page.
- **17 AlSi10Mg spectra:** the 6 Sobol runs and trials 6 and 8 to 17 ([#35](https://github.com/vertical-cloud-lab/caliber/issues/35#issuecomment-7362460908)); trial 7 has no file.
