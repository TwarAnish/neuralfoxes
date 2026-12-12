"""
07_erp_spn.py — ERPs and the SPN for one subject (lecture 03: epoch -> baseline -> average per condition).

SPN = ERP(symmetric) - ERP(asymmetric), averaged over the 14 posterior electrodes, 300-600 ms (as authors).
Perspective cost (per task) = SPN frontoparallel - SPN perspective.
NOTE: these are single-subject numbers. The statistics (paired t-tests, 0.35 uV equivalence test)
      compare participants and are done later on all subjects.
Output:  sub-XXX_step07_ave.fif (8 ERPs), _spn.json, _spn.csv
Figures: 07_butterfly.png, 07_erp_roi.png, 07_spn_topomaps.png
"""
import sys

import matplotlib.pyplot as plt
import mne
import numpy as np
import pandas as pd

from config import ROI, SPN_WINDOW
from utils import fname, save_fig, save_json, log

STEP = 7
TASKS = {"reg": "Regularity task", "lum": "Luminance task"}
ANGLES = {"front": "frontoparallel", "perp": "perspective"}


def load_data(subject):
    return mne.read_epochs(fname(subject, 6, "epo.fif"))


def roi_mean(evoked):
    """Mean over the ROI electrodes in the SPN window, in microvolts."""
    return float(evoked.copy().pick(ROI).crop(*SPN_WINDOW).data.mean() * 1e6)


def process(epochs):
    erps = {}
    for task in TASKS:
        for angle in ANGLES:
            for reg in ["sym", "asym"]:
                ev = epochs[f"{task}/{angle}/{reg}"].average()
                ev.comment = f"{task}/{angle}/{reg}"
                erps[ev.comment] = ev
    rows = []
    for task in TASKS:
        for angle in ANGLES:
            s, a = erps[f"{task}/{angle}/sym"], erps[f"{task}/{angle}/asym"]
            rows.append({"task": task, "angle": angle, "sym_uV": roi_mean(s), "asym_uV": roi_mean(a),
                         "SPN_uV": roi_mean(s) - roi_mean(a), "n_sym": s.nave, "n_asym": a.nave})
    table = pd.DataFrame(rows)
    cost = {t: float(table.query("task == @t and angle == 'front'").SPN_uV.iloc[0]
                     - table.query("task == @t and angle == 'perp'").SPN_uV.iloc[0]) for t in TASKS}
    return erps, table, cost


def save_data(subject, epochs, erps, table, cost):
    mne.write_evokeds(fname(subject, STEP, "ave.fif"), list(erps.values()), overwrite=True)
    table.round(3).to_csv(fname(subject, STEP, "spn.csv"), index=False)
    save_json({"spn": table.round(3).to_dict(orient="records"), "perspective_cost_uV": cost,
               "roi": ROI, "window_s": SPN_WINDOW}, fname(subject, STEP, "spn.json"))
    # butterfly of all trials
    fig = epochs.average().plot_joint(times=[0.1, 0.17, 0.3, 0.45], show=False,
                                      title=f"sub-{subject} · butterfly plot, all {len(epochs)} clean trials")
    save_fig(fig, subject, "07_butterfly")
    # ROI waveforms per block + difference waves
    t = epochs.times * 1000
    wave = lambda ev: ev.copy().pick(ROI).data.mean(0) * 1e6
    fig, axes = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True)
    for r, task in enumerate(TASKS):
        for c, angle in enumerate(ANGLES):
            ax = axes[r, c]
            ax.plot(t, wave(erps[f"{task}/{angle}/asym"]), color="#2e8b57", label="asymmetric")
            ax.plot(t, wave(erps[f"{task}/{angle}/sym"]), color="#7b3fa0", label="symmetric")
            row = table.query("task == @task and angle == @angle").iloc[0]
            ax.set_title(f"{TASKS[task]} · {ANGLES[angle]}\nSPN = {row.SPN_uV:.2f} µV "
                         f"(n = {row.n_sym}/{row.n_asym})", fontsize=9)
        ax = axes[r, 2]
        diff = {a: wave(erps[f"{task}/{a}/sym"]) - wave(erps[f"{task}/{a}/asym"]) for a in ANGLES}
        ax.plot(t, diff["front"], "k-", label="SPN frontoparallel")
        ax.plot(t, diff["perp"], "k--", label="SPN perspective")
        ax.plot(t, diff["front"] - diff["perp"], color="#c0392b", label="perspective cost")
        ax.set_title(f"Difference waves · cost = {cost[task]:.2f} µV", fontsize=9)
        axes[r, 0].set_ylabel("µV (14 posterior electrodes)")
    for ax in axes.flat:
        ax.axvspan(SPN_WINDOW[0] * 1000, SPN_WINDOW[1] * 1000, color="gold", alpha=0.18)
        ax.axhline(0, color="k", lw=0.5)
        ax.axvline(0, color="k", lw=0.5)
    axes[0, 0].legend(fontsize=8)
    axes[0, 2].legend(fontsize=7)
    for ax in axes[1]:
        ax.set_xlabel("Time (ms)")
    fig.suptitle(f"sub-{subject} · ERPs at the 14 posterior electrodes (yellow = 300-600 ms SPN window)")
    fig.tight_layout()
    save_fig(fig, subject, "07_erp_roi")
    # scalp maps of the SPN
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.2))
    for ax, (task, angle) in zip(axes, [(t_, a_) for t_ in TASKS for a_ in ANGLES]):
        d = mne.combine_evoked([erps[f"{task}/{angle}/sym"], erps[f"{task}/{angle}/asym"]], weights=[1, -1])
        d.plot_topomap(times=[np.mean(SPN_WINDOW)], average=SPN_WINDOW[1] - SPN_WINDOW[0], axes=ax, show=False,
                       colorbar=False, vlim=(-5, 5), sensors=False)
        ax.set_title(f"{TASKS[task].split()[0]} · {ANGLES[angle]}", fontsize=9)
    fig.suptitle(f"sub-{subject} · symmetric - asymmetric, 300-600 ms (±5 µV, blue = negative)")
    save_fig(fig, subject, "07_spn_topomaps")


def main(subject):
    epochs = load_data(subject)
    erps, table, cost = process(epochs)
    save_data(subject, epochs, erps, table, cost)
    log(STEP, subject, "SPN (µV): " + ", ".join(f"{r.task}/{r.angle} {r.SPN_uV:.2f}" for r in table.itertuples())
        + f" | perspective cost: reg {cost['reg']:.2f}, lum {cost['lum']:.2f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
