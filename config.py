"""
config.py — every setting of the NeuralFoxes pipeline in ONE place (WBS 06, tip 6: "Don't repeat yourself").

All numbered scripts import this file. To change a parameter, change it here only.
Replication of: Karakashevska et al. (2025), Cortex 189, 59-75. Dataset: OpenNeuro ds005841.
"""
import os
from pathlib import Path

import mne

# --------------------------------------------------------------------------- paths
PROJECT_ROOT = Path(__file__).resolve().parent
# Where the BIDS dataset lives. Default: <project>/data/ds005841.
# You can point somewhere else without editing code:  set NF_BIDS_ROOT=D:\...\ds005841
BIDS_ROOT = Path(os.environ.get("NF_BIDS_ROOT", PROJECT_ROOT / "data" / "ds005841"))
DERIV_ROOT = PROJECT_ROOT / "derivatives"          # all outputs (per subject) go here

# --------------------------------------------------------------------------- dataset
DATASET = "ds005841"
SUBJECTS = ["001"]                                 # Milestone 3: one subject. Later: all 48.
# The 4 main blocks. signalvr / signalscreen are the signal-quality check runs -> not used.
RUNS = ["regfront", "regperp", "lumfront", "lumperp"]

# The events.tsv files in ds005841 are placeholders (4 dummy rows), so we read the REAL triggers
# from the BioSemi 'Status' channel. Each block has a base code; within a block:
#   base+0 = symmetric / light, base+1 = symmetric / dark, base+2 = asymmetric / light, base+3 = asymmetric / dark
BLOCKS = {
    "regfront": {"task": "reg", "angle": "front", "base": 1},
    "regperp":  {"task": "reg", "angle": "perp",  "base": 5},
    "lumfront": {"task": "lum", "angle": "front", "base": 11},
    "lumperp":  {"task": "lum", "angle": "perp",  "base": 15},
}
STIMULI = [("sym", "light"), ("sym", "dark"), ("asym", "light"), ("asym", "dark")]
EXTERNAL_CHANNELS = [f"EXG{i}" for i in range(1, 9)]   # flat in this dataset (no EOG recorded)
STIM_CHANNEL = "Status"
MONTAGE = "biosemi64"                                  # NOT biosemi32
LINE_FREQ = 50.0                                       # UK mains; the sidecar wrongly says 60 Hz

# --------------------------------------------------------------------------- preprocessing
SFREQ = 256.0            # resampled while loading (same rate as the authors; keeps files small)

# Step 02 - bad channels (PyPREP). PyPREP runs on a 1 Hz high-passed copy, as it expects.
PYPREP_L_FREQ = 1.0
PYPREP_RANSAC = True
MANUAL_BADS = {          # channels you decide are bad after looking at the data, per subject
    "001": [],
}

# Step 03 - filter. Authors: 25 Hz low-pass only. Ours: add a 0.1 Hz high-pass against slow drift.
L_FREQ = 0.1
H_FREQ = 30.0            # below 50 Hz -> no notch filter needed (WBS 04)

# Step 04 - reference
REFERENCE = "average"    # same as authors; also what ICLabel expects

# Step 05 - ICA + ICLabel
ICA_L_FREQ, ICA_H_FREQ = 1.0, 100.0   # ICA is fitted on a 1-100 Hz copy (ICLabel was trained on that)
ICA_METHOD = "picard"
ICA_FIT_PARAMS = dict(ortho=False, extended=True)  # = extended infomax, the algorithm ICLabel expects
ICA_N_COMPONENTS = 30
ICLABEL_KEEP = ["brain", "other"]     # course rule (WBS 04): remove if top label is NOT brain/other ...
ICLABEL_THRESHOLD = 0.80              # ... AND its probability is > 80 %
ICA_MANUAL = {           # after LOOKING at the components (figures/05_*), override ICLabel here
    "001": {"exclude": [], "keep": [16]},   # IC16: mixed brain/line-noise, kept (WBS 05: when in doubt, keep it)
}

# Step 06 - epochs + bad-epoch removal
TMIN, TMAX = -0.5, 0.7                # same as authors
BASELINE = (-0.2, 0.0)                # same as authors
AUTOREJECT_N_INTERPOLATE = [1, 4, 8]
AUTOREJECT_CONSENSUS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
AUTOREJECT_CV = 5

# --------------------------------------------------------------------------- analysis (ERP / SPN)
# The 14 posterior electrodes and the time window used by the authors
ROI = ["P3", "P5", "P7", "P9", "PO7", "PO3", "O1",
       "P4", "P6", "P8", "P10", "PO8", "PO4", "O2"]
SPN_WINDOW = (0.3, 0.6)
EQUIVALENCE_BOUND_UV = 0.35          # smallest meaningful perspective cost (preregistered by authors)

# --------------------------------------------------------------------------- misc
RANDOM_STATE = 42
N_JOBS = 1
mne.set_log_level("WARNING")


def event_id():
    """Mapping 'task/angle/regularity/luminance' -> trigger code, e.g. 'reg/front/sym/light': 1."""
    ids = {}
    for block in BLOCKS.values():
        for k, (reg, lum) in enumerate(STIMULI):
            ids[f"{block['task']}/{block['angle']}/{reg}/{lum}"] = block["base"] + k
    return ids
