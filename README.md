# NeuralFoxes — EEG replication of Karakashevska et al. (2025)

Team: Aayushi Jaiswal, Anish Tangadpalliwar, Mayuresh Shendkar
Course: Signal processing & analysis of human brain potentials (EEG), Universität Stuttgart

**Paper:** Karakashevska, Batterley, Yao & Makin (2025). *They look virtually the same: Extraretinal representation of symmetry in virtual reality.* Cortex 189, 59–75. doi:10.1016/j.cortex.2025.05.008
**Data:** OpenNeuro [ds005841](https://openneuro.org/datasets/ds005841) (BIDS, BioSemi 64 channels, 512 Hz, 48 participants)

**Research question:** Does the brain's symmetry response (SPN) stay the same when a pattern is viewed at an angle in VR?

---

## 1. What this code does

It cleans the EEG of one participant at a time and computes the **SPN** (Sustained Posterior Negativity):
the ERP to symmetric patterns minus the ERP to asymmetric patterns, at 14 posterior electrodes, 300–600 ms.
It does this for the 4 blocks (Regularity / Luminance task × frontoparallel / perspective view) and computes the
**perspective cost** = SPN frontoparallel − SPN perspective.

```
raw .bdf ─► 01 events ─► 02 bad channels ─► 03 filter ─► 04 interpolate + reference ─► 05 ICA ─► 06 epochs + Autoreject ─► 07 ERP / SPN ─► 08 report
```

The structure follows the course's tips for analysis scripts (WBS 06, van Vliet 2020):
one script per step · each script handles one subject · one master script with the loop over subjects ·
every step saves its result **and** sanity-check figures · all settings in `config.py` · scratch work in `explore/`.

## 2. Folder structure

```
neuralfoxes/
├── README.md                 this file
├── requirements.txt          packages + versions
├── config.py                 ALL settings (paths, filters, ICA, ROI, ...). Change things here only.
├── utils.py                  small helpers (file names, saving figures/JSON)
├── run_pipeline.py           master script: runs the steps for the chosen subjects
├── 00_download_data.py       download subjects from OpenNeuro
├── 01_load_events.py         load 4 runs, real events from Status channel, montage, resample
├── 02_bad_channels.py        PyPREP: find broken electrodes
├── 03_filter.py              0.1–30 Hz band-pass
├── 04_rereference.py         interpolate bad channels, average reference
├── 05_ica.py                 ICA + ICLabel (+ manual overrides)
├── 06_epochs.py              epochs −0.5..0.7 s, baseline, Autoreject
├── 07_erp_spn.py             ERPs, SPN, perspective cost
├── 08_report.py              HTML report with all figures and numbers
├── docs/pipeline_table.md    authors vs our pipeline (= ≈ ≠, with reasons)
├── explore/                  scratch notebooks/scripts (not part of the pipeline)
├── data/ds005841/            the BIDS dataset (not in git)
└── derivatives/sub-XXX/      all outputs of one subject (not in git)
    ├── sub-XXX_stepNN_*.fif/.json/.csv
    ├── figures/NN_*.png      sanity-check figures, numbered by step
    └── sub-XXX_report.html   everything in one page
```

## 3. Setup (once)

```bash
# 1. create a virtual environment (Python 3.11 or newer)
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

# 2. install the packages
pip install -r requirements.txt
```

## 4. Get the data

**Option A – download:**
```bash
python 00_download_data.py          # downloads config.SUBJECTS (default: 001), ~185 MB per subject
```

**Option B – you already downloaded it** (e.g. with notebook 02): either move the `ds005841` folder to
`data/ds005841`, or tell the code where it is with an environment variable:
```bash
set NF_BIDS_ROOT=D:\InfoTech\Sem 2 - WiSe26-27\EEG\Project\ds005841        # Windows cmd
$env:NF_BIDS_ROOT="D:\InfoTech\Sem 2 - WiSe26-27\EEG\Project\ds005841"     # PowerShell
```
The code expects `<BIDS_ROOT>/sub-001/eeg/sub-001_task-regfront_eeg.bdf` (and regperp, lumfront, lumperp).

## 5. Run

```bash
python run_pipeline.py                       # all steps for config.SUBJECTS  (~2-3 min per subject)
python run_pipeline.py --subjects 001 002    # other subjects
python run_pipeline.py --steps 5 6 7 8       # re-run only some steps (earlier outputs must exist)
python 05_ica.py 001                         # or run one step directly
python run_pipeline.py --cleanup             # delete big intermediate raw files afterwards (~400 MB/subject)
```
Then open `derivatives/sub-001/sub-001_report.html`.

## 6. The steps in detail

| Step | What & why | Course | Key settings (`config.py`) |
|---|---|---|---|
| 01 | Read the 4 blocks; take the **real** triggers from the `Status` channel (the `events.tsv` files are placeholders); drop the 8 flat EXG channels; BioSemi-64 positions; line frequency 50 Hz (sidecar wrongly says 60); join blocks; resample to 256 Hz | WBS 02 | `RUNS`, `BLOCKS`, `SFREQ` |
| 02 | **PyPREP** marks broken channels (flat, noisy, uncorrelated, RANSAC) on a 1 Hz high-passed copy | WBS 04 step 1 | `MANUAL_BADS` |
| 03 | **Band-pass 0.1–30 Hz**: removes slow drift and 50 Hz mains (no notch needed below 50 Hz) | WBS 04 step 2 | `L_FREQ`, `H_FREQ` |
| 04 | **Interpolate** bad channels, **average reference** | WBS 04 step 4 | `REFERENCE` |
| 05 | **ICA** (Picard extended) fitted on a 1–100 Hz copy of all 4 blocks; **ICLabel** removes components whose top label is not brain/other with p > 0.80; manual overrides | WBS 04 step 5, WBS 05 | `ICA_*`, `ICLABEL_*`, `ICA_MANUAL` |
| 06 | **Epochs** −500..700 ms, baseline −200..0 ms; **Autoreject** drops/repairs bad epochs | WBS 04 step 6, lecture 03 | `TMIN`, `TMAX`, `BASELINE`, `AUTOREJECT_*` |
| 07 | **ERP** per condition, **SPN** at the ROI in 300–600 ms, perspective cost | Lecture 03 | `ROI`, `SPN_WINDOW` |
| 08 | HTML **report** with all figures and numbers | WBS 06 tip 5 | – |

Trigger codes (Status channel): 1–4 regfront, 5–8 regperp, 11–14 lumfront, 15–18 lumperp.
Within a block: +0 symmetric/light, +1 symmetric/dark, +2 asymmetric/light, +3 asymmetric/dark.

## 7. Sanity checks — what to look at after each run

| Figure | Check |
|---|---|
| `01_events.png` | 128 trials per block (lumperp of sub-001 has 123: recording stopped early) |
| `02_bad_channels.png` | How many channels are bad and why? (> ~10 % → look at the data) |
| `03_psd_before_after.png` | Is the 50 Hz peak gone? Drift reduced? |
| `04_interpolated_channels.png` | Do the repaired channels look like normal EEG? |
| `05_ica_components.png` | Which components were removed (red)? |
| `05_ica_props_ICxx.png` | **Check every removed component by eye** with the WBS 05 checklist (topoplot, epochs image, ERP, spectrum, variance). If you disagree with ICLabel, add the number to `ICA_MANUAL[subject]["keep"]` (or `"exclude"`) and re-run steps 5–8. *When in doubt, keep it.* |
| `05_ica_before_after.png` | Blinks in Fp1/Fpz/Fp2 gone, posterior channels unchanged? |
| `06_trial_counts.png`, `06_autoreject_log.png` | How many trials per condition are left? Balanced? |
| `07_butterfly.png` | Flat baseline, clear response after 0 ms? |
| `07_erp_roi.png`, `07_spn_topomaps.png` | Is the symmetry effect a **negativity at the back of the head**? |

## 8. Known problems with the dataset (and what we do)

- `events.tsv` files contain 4 dummy rows → real events from the `Status` channel (step 01).
- `eeg.json` says 60 Hz line frequency and a 0.1–40 Hz filter → wrong; we set 50 Hz and filter ourselves.
- EXG1–8 are flat (no EOG/mastoids recorded) → dropped; blinks are removed with ICA.
- No response triggers → the paper's < 80 % accuracy exclusion cannot be applied.
- Some runs are shorter (sub-001 lumperp: 123/128 trials) → trial counts are reported.
- `signalvr` / `signalscreen` runs are signal-quality checks → not used.

## 9. First results: sub-001 (Milestone 3)

| Item | sub-001 |
|---|---|
| Trials | 507 found, 506 epoched, 493 kept after Autoreject (97.4 %) |
| Bad channels | FC3, POz (high-frequency noise), O1 (spectrum), Iz (RANSAC) → interpolated (6.2 %) |
| ICA | 9/30 components removed: 2 eye (blink, horizontal movement), 5 muscle, 1 channel noise, 1 line noise (single electrode, last block). IC16 kept after manual check (mixed brain/line noise) |

| Block | SPN (µV) |
|---|---|
| Regularity · frontoparallel | −4.26 |
| Regularity · perspective | −2.35 |
| Luminance · frontoparallel | −2.22 |
| Luminance · perspective | −1.20 |

Perspective cost (frontoparallel − perspective SPN): Regularity −1.91 µV, Luminance −1.01 µV
(negative = the SPN is weaker at an angle). One subject only, ~60 trials per condition: no conclusions yet.
The paired t-tests and the 0.35 µV equivalence test need all subjects (next milestone).

Note: keeping IC16 changed the SPN values by up to 1 µV and the trials kept from 86.6 % to 97.4 %.
Small preprocessing decisions matter ("garden of forking paths", WBS 06).

## 10. Reproducibility

- All random steps (PyPREP RANSAC, ICA, Autoreject) use `RANDOM_STATE = 42`.
- Package versions are pinned in `requirements.txt`. ICA results can still differ slightly between computers / versions (Jas et al., 2018).
- `derivatives/pipeline_log.txt` records which step ran when and how long it took.
- Keep stable code on `main`; try things on a separate git branch or in `explore/`.

## 11. Next steps

1. Check sub-001's ICA components by eye; adjust `ICA_MANUAL` if needed.
2. Download more subjects, add them to `SUBJECTS`, run `run_pipeline.py`.
3. New aggregating script (e.g. `09_group_stats.py`): grand average, paired t-tests, 0.35 µV equivalence test.
