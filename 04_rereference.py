"""
04_rereference.py — repair bad channels (spherical interpolation) and re-reference to the average.

Why: interpolation rebuilds the broken channels from their neighbours, so every subject has all
     64 channels. Average reference = same as the authors, and what ICLabel expects (WBS 04).
Output:  sub-XXX_step04_raw.fif, figure 04_interpolated_channels.png
"""
import sys

import matplotlib.pyplot as plt
import mne

from config import REFERENCE
from utils import fname, save_fig, log

STEP = 4


def load_data(subject):
    return mne.io.read_raw_fif(fname(subject, 3, "raw.fif"), preload=True)


def process(raw):
    bads = list(raw.info["bads"])
    out = raw.copy().interpolate_bads(reset_bads=True)
    out.set_eeg_reference(REFERENCE)
    return out, bads


def save_data(subject, raw_before, raw_after, bads):
    raw_after.save(fname(subject, STEP, "raw.fif"), overwrite=True)
    if not bads:
        return
    # sanity check: each bad channel before vs after interpolation (10 s)
    t0, t1 = 100.0, 110.0
    fig, axes = plt.subplots(len(bads), 1, figsize=(10, 1.6 * len(bads)), sharex=True, squeeze=False)
    for ax, ch in zip(axes[:, 0], bads):
        b, t = raw_before.get_data(picks=[ch], tmin=t0, tmax=t1, return_times=True)
        a = raw_after.get_data(picks=[ch], tmin=t0, tmax=t1)
        ax.plot(t, (b[0] - b[0].mean()) * 1e6, color="#c0392b", lw=0.5, label="before (bad)")
        ax.plot(t, (a[0] - a[0].mean()) * 1e6, color="#1f3b73", lw=0.7, label="after (interpolated)")
        ax.set_ylabel(f"{ch}\nµV")
    axes[0, 0].legend(loc="upper right", fontsize=8)
    axes[-1, 0].set_xlabel("Time (s)")
    fig.suptitle(f"sub-{subject} · bad channels before / after interpolation")
    save_fig(fig, subject, "04_interpolated_channels")


def main(subject):
    raw = load_data(subject)
    reref, bads = process(raw)
    save_data(subject, raw, reref, bads)
    log(STEP, subject, f"interpolated {bads}, reference = {REFERENCE}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
