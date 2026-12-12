"""utils.py — small helpers shared by all steps: file names, saving figures and JSON."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")            # no windows pop up; figures are saved to disk
import matplotlib.pyplot as plt

from config import DERIV_ROOT, BIDS_ROOT


def subject_dir(subject):
    d = DERIV_ROOT / f"sub-{subject}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fig_dir(subject):
    d = subject_dir(subject) / "figures"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fname(subject, step, kind):
    """Standard file name, e.g. fname('001', 3, 'raw.fif') -> derivatives/sub-001/sub-001_step03_raw.fif"""
    return subject_dir(subject) / f"sub-{subject}_step{step:02d}_{kind}"


def bdf_path(subject, run):
    return BIDS_ROOT / f"sub-{subject}" / "eeg" / f"sub-{subject}_task-{run}_eeg.bdf"


def save_fig(fig, subject, name):
    """Save a sanity-check figure as derivatives/sub-XXX/figures/<name>.png and close it."""
    path = fig_dir(subject) / f"{name}.png"
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return path


def save_json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=2, default=str))


def load_json(path):
    return json.loads(Path(path).read_text())


def log(step, subject, msg):
    print(f"[step {step:02d} | sub-{subject}] {msg}")
