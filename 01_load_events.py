"""
01_load_events.py — load the 4 recordings of one subject and attach the REAL events.

Why: the events.tsv files in ds005841 are placeholders (4 dummy rows per run). The real 128 trial
onsets per block are stored as trigger codes in the BioSemi 'Status' channel.

What it does:
  1. read the 4 .bdf files (regfront, regperp, lumfront, lumperp)
  2. find the stimulus triggers in the Status channel and store them as annotations
  3. drop the 8 flat EXG channels and the Status channel
  4. set the BioSemi-64 electrode positions and the correct 50 Hz line frequency
  5. join the 4 blocks into one recording and resample to 256 Hz (saves disk space)
Output:  sub-XXX_step01_raw.fif, sub-XXX_step01_trialcounts.json, figure 01_events.png
"""
import sys

import matplotlib.pyplot as plt
import mne

from config import (RUNS, BLOCKS, STIM_CHANNEL, EXTERNAL_CHANNELS, MONTAGE, LINE_FREQ, SFREQ, event_id)
from utils import bdf_path, fname, save_fig, save_json, log

STEP = 1


def load_data(subject):
    return {run: mne.io.read_raw_bdf(bdf_path(subject, run), preload=True) for run in RUNS}


def process(subject, raws):
    code_to_name = {code: name for name, code in event_id().items()}
    counts, prepared = {}, []
    for run, raw in raws.items():
        events = mne.find_events(raw, stim_channel=STIM_CHANNEL, shortest_event=1, initial_event=True)
        base = BLOCKS[run]["base"]
        events = events[(events[:, 2] >= base) & (events[:, 2] <= base + 3)]   # stimulus codes only
        counts[run] = int(len(events))
        annot = mne.annotations_from_events(events, raw.info["sfreq"], event_desc=code_to_name,
                                            orig_time=raw.info["meas_date"])
        raw.set_annotations(annot)
        raw.drop_channels(EXTERNAL_CHANNELS + [STIM_CHANNEL])
        prepared.append(raw)
        log(STEP, subject, f"{run}: {counts[run]} trials, {raw.times[-1]:.0f} s")
    raw = mne.concatenate_raws(prepared)
    raw.set_montage(MONTAGE)
    raw.info["line_freq"] = LINE_FREQ
    raw.resample(SFREQ)
    return raw, counts


def save_data(subject, raw, counts):
    raw.save(fname(subject, STEP, "raw.fif"), overwrite=True)
    save_json(counts, fname(subject, STEP, "trialcounts.json"))
    # sanity check: where are the events in time, per condition?
    events, ids = mne.events_from_annotations(raw, event_id=event_id())
    colors = {code: plt.cm.tab20(i % 20) for i, code in enumerate(sorted(ids.values()))}
    fig = mne.viz.plot_events(events, sfreq=raw.info["sfreq"], event_id=ids, color=colors, show=False)
    fig.set_size_inches(10, 5)
    fig.suptitle(f"sub-{subject} · real events from the Status channel (total {len(events)})")
    save_fig(fig, subject, "01_events")


def main(subject):
    raws = load_data(subject)
    raw, counts = process(subject, raws)
    save_data(subject, raw, counts)
    log(STEP, subject, f"done: {sum(counts.values())} trials, {raw.times[-1]:.0f} s, {len(raw.ch_names)} channels")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
