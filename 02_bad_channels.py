"""
02_bad_channels.py — find broken electrodes automatically with PyPREP (+ optional manual list).

Why first (WBS 04): a noisy channel would otherwise spoil the filter check, the average reference and the ICA.
How: PyPREP checks each channel for flat signal, extreme amplitude, high-frequency noise,
     low correlation with neighbours and RANSAC prediction errors. It runs on a 1 Hz high-passed copy.
The channels are only MARKED here; they are repaired (interpolated) in step 04.
Output:  sub-XXX_step02_bads.json, figure 02_bad_channels.png
"""
import sys

import mne
from pyprep.find_noisy_channels import NoisyChannels

from config import PYPREP_L_FREQ, PYPREP_RANSAC, MANUAL_BADS, RANDOM_STATE
from utils import fname, save_fig, save_json, log

STEP = 2


def load_data(subject):
    return mne.io.read_raw_fif(fname(subject, 1, "raw.fif"), preload=True)


def process(subject, raw):
    nc = NoisyChannels(raw.copy().filter(PYPREP_L_FREQ, None), random_state=RANDOM_STATE)
    nc.find_all_bads(ransac=PYPREP_RANSAC)
    reasons = {k: [str(c) for c in v] for k, v in nc.get_bads(as_dict=True).items() if v and k != "bad_all"}
    manual = MANUAL_BADS.get(subject, [])
    if manual:
        reasons["manual"] = manual
    bads = sorted(set(str(c) for c in nc.get_bads()) | set(manual))
    return {"bads": bads, "reasons": reasons, "n_channels": len(raw.ch_names),
            "percent_bad": round(100 * len(bads) / len(raw.ch_names), 1)}


def save_data(subject, raw, result):
    save_json(result, fname(subject, STEP, "bads.json"))
    raw.info["bads"] = result["bads"]
    fig = raw.plot_sensors(show_names=True, show=False)
    fig.set_size_inches(6, 6)
    fig.suptitle(f"sub-{subject} · bad channels (red): {', '.join(result['bads']) or 'none'}", fontsize=10)
    save_fig(fig, subject, "02_bad_channels")


def main(subject):
    raw = load_data(subject)
    result = process(subject, raw)
    save_data(subject, raw, result)
    log(STEP, subject, f"bad channels: {result['bads']} ({result['percent_bad']} %) reasons: {result['reasons']}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
