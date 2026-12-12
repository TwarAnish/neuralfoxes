"""
06_epochs.py — cut epochs around each stimulus and remove the remaining bad epochs with Autoreject.

Epochs: -500 to 700 ms, baseline -200 to 0 ms (same as authors).
Bad epochs: Autoreject (local) learns a rejection threshold per channel from the data and repairs or
            drops bad epochs. Authors used a fixed +-100 uV threshold.
Output:  sub-XXX_step06_epo.fif, _rejectlog.npz, _trialcounts.json
Figures: 06_autoreject_log.png, 06_trial_counts.png
"""
import sys

import matplotlib.pyplot as plt
import mne
import numpy as np
from autoreject import AutoReject

from config import (TMIN, TMAX, BASELINE, AUTOREJECT_N_INTERPOLATE, AUTOREJECT_CONSENSUS, AUTOREJECT_CV,
                    RANDOM_STATE, N_JOBS, event_id)
from utils import fname, save_fig, save_json, log

STEP = 6
BLOCK_NAMES = ["reg/front", "reg/perp", "lum/front", "lum/perp"]


def load_data(subject):
    return mne.io.read_raw_fif(fname(subject, 5, "raw.fif"), preload=True)


def process(raw):
    events, ids = mne.events_from_annotations(raw, event_id=event_id())
    epochs = mne.Epochs(raw, events, ids, tmin=TMIN, tmax=TMAX, baseline=BASELINE, preload=True,
                        reject_by_annotation=True)
    ar = AutoReject(n_interpolate=AUTOREJECT_N_INTERPOLATE, consensus=AUTOREJECT_CONSENSUS, cv=AUTOREJECT_CV,
                    random_state=RANDOM_STATE, n_jobs=N_JOBS, verbose=False)
    clean, reject_log = ar.fit_transform(epochs, return_log=True)
    counts = {"events_found": int(len(events)), "epochs_before": int(len(epochs)), "epochs_after": int(len(clean)),
              "percent_kept": round(100 * len(clean) / len(epochs), 1)}
    for c in BLOCK_NAMES:
        for reg in ["sym", "asym"]:
            counts[f"{c}/{reg}"] = {"before": int(len(epochs[f"{c}/{reg}"])), "after": int(len(clean[f"{c}/{reg}"]))}
    return epochs, clean, reject_log, counts


def save_data(subject, clean, reject_log, counts):
    clean.save(fname(subject, STEP, "epo.fif"), overwrite=True)
    np.savez(fname(subject, STEP, "rejectlog.npz"), bad_epochs=reject_log.bad_epochs, labels=reject_log.labels)
    save_json(counts, fname(subject, STEP, "trialcounts.json"))
    fig = reject_log.plot("horizontal", show=False)
    fig.set_size_inches(12, 5)
    fig.suptitle(f"sub-{subject} · Autoreject: red = bad segment, blue = interpolated, rows marked = dropped")
    save_fig(fig, subject, "06_autoreject_log")
    conds = [k for k in counts if "/" in k]
    fig, ax = plt.subplots(figsize=(9, 3.5))
    x = np.arange(len(conds))
    ax.bar(x - 0.2, [counts[c]["before"] for c in conds], 0.4, label="before", color="#bbbbbb")
    ax.bar(x + 0.2, [counts[c]["after"] for c in conds], 0.4, label="after Autoreject", color="#1f3b73")
    ax.set_xticks(x, conds, rotation=30, ha="right")
    ax.set_ylabel("trials")
    ax.legend()
    ax.set_title(f"sub-{subject} · trials per condition: {counts['epochs_after']}/{counts['epochs_before']} kept "
                 f"({counts['percent_kept']} %)")
    save_fig(fig, subject, "06_trial_counts")


def main(subject):
    raw = load_data(subject)
    epochs, clean, reject_log, counts = process(raw)
    save_data(subject, clean, reject_log, counts)
    log(STEP, subject, f"epochs kept: {counts['epochs_after']}/{counts['epochs_before']} ({counts['percent_kept']} %)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
