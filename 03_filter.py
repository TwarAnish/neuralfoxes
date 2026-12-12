"""
03_filter.py — band-pass filter 0.1-30 Hz.

Why: the raw BioSemi data has large slow drifts (no hardware high-pass) and 50 Hz mains noise.
     0.1 Hz high-pass removes the drift; 30 Hz low-pass removes muscle noise and the 50 Hz line noise,
     so no extra notch filter is needed (WBS 04). Authors used a 25 Hz low-pass only.
Output:  sub-XXX_step03_raw.fif, figure 03_psd_before_after.png  (check: is the 50 Hz peak gone?)
"""
import sys

import matplotlib.pyplot as plt
import mne
import numpy as np

from config import L_FREQ, H_FREQ
from utils import fname, load_json, save_fig, log

STEP = 3


def load_data(subject):
    raw = mne.io.read_raw_fif(fname(subject, 1, "raw.fif"), preload=True)
    raw.info["bads"] = load_json(fname(subject, 2, "bads.json"))["bads"]
    return raw


def process(raw):
    return raw.copy().filter(L_FREQ, H_FREQ, fir_design="firwin")


def save_data(subject, raw_before, raw_after):
    raw_after.save(fname(subject, STEP, "raw.fif"), overwrite=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
    for ax, raw, title in [(axes[0], raw_before, "before (raw, unfiltered)"),
                           (axes[1], raw_after, f"after ({L_FREQ}-{H_FREQ} Hz)")]:
        psd = raw.compute_psd(fmax=100, picks="eeg", exclude="bads", n_fft=1024)
        ax.plot(psd.freqs, 10 * np.log10(psd.get_data().T * 1e12), lw=0.4, alpha=0.6)
        ax.axvline(50, color="k", ls=":", lw=0.8)
        ax.set(title=title, xlabel="Frequency (Hz)")
    axes[0].set_ylabel("Power (dB re 1 µV²/Hz)")
    fig.suptitle(f"sub-{subject} · power spectrum (dotted line = 50 Hz mains)")
    fig.tight_layout()
    save_fig(fig, subject, "03_psd_before_after")


def main(subject):
    raw = load_data(subject)
    filtered = process(raw)
    save_data(subject, raw, filtered)
    log(STEP, subject, f"filtered {L_FREQ}-{H_FREQ} Hz")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
