"""
05_ica.py — ICA to remove eye blinks, muscle and other non-brain signals.

Why: no eye electrodes (EOG) were recorded, so ICA is the only way to remove blinks.
How (WBS 04 / 05):
  1. make a COPY of the data filtered 1-100 Hz, bad channels interpolated, average reference
     (ICA works best without slow drift, and ICLabel was trained on 1-100 Hz average-referenced data)
  2. fit ICA (picard, extended = extended infomax) on ALL 4 blocks together
  3. ICLabel classifies every component; rule: remove if top label is NOT brain/other AND prob > 0.80
  4. your manual overrides from config.ICA_MANUAL are applied ("when in doubt, keep it")
  5. apply the ICA to the main 0.1-30 Hz data from step 04
Output:  sub-XXX_step05_raw.fif, _ica.fif, _iclabel.csv
Figures: 05_ica_components.png (all), 05_ica_props_ICxx.png (each removed one: CHECK THESE BY EYE),
         05_ica_before_after.png
"""
import sys

import matplotlib.pyplot as plt
import mne
import pandas as pd
from mne_icalabel import label_components

from config import (ICA_L_FREQ, ICA_H_FREQ, ICA_METHOD, ICA_FIT_PARAMS, ICA_N_COMPONENTS, ICLABEL_KEEP,
                    ICLABEL_THRESHOLD, ICA_MANUAL, REFERENCE, RANDOM_STATE)
from utils import fname, load_json, save_fig, log

STEP = 5


def load_data(subject):
    raw_for_ica = mne.io.read_raw_fif(fname(subject, 1, "raw.fif"), preload=True)
    raw_for_ica.info["bads"] = load_json(fname(subject, 2, "bads.json"))["bads"]
    raw_main = mne.io.read_raw_fif(fname(subject, 4, "raw.fif"), preload=True)
    return raw_for_ica, raw_main


def make_ica_copy(raw):
    ica_raw = raw.copy().filter(ICA_L_FREQ, ICA_H_FREQ, fir_design="firwin")
    ica_raw.interpolate_bads(reset_bads=True)
    ica_raw.set_eeg_reference(REFERENCE)
    return ica_raw


def process(subject, raw_for_ica, raw_main):
    ica_raw = make_ica_copy(raw_for_ica)
    ica = mne.preprocessing.ICA(n_components=ICA_N_COMPONENTS, method=ICA_METHOD, fit_params=ICA_FIT_PARAMS,
                                random_state=RANDOM_STATE, max_iter="auto")
    ica.fit(ica_raw)
    labels = label_components(ica_raw, ica, method="iclabel")
    table = pd.DataFrame({"component": range(ica.n_components_), "label": labels["labels"],
                          "probability": labels["y_pred_proba"].round(3)})
    table["iclabel_remove"] = [(l not in ICLABEL_KEEP) and (p > ICLABEL_THRESHOLD)
                               for l, p in zip(table.label, table.probability)]
    manual = ICA_MANUAL.get(subject, {})
    exclude = set(table.component[table.iclabel_remove]) | set(manual.get("exclude", []))
    exclude -= set(manual.get("keep", []))
    table["removed"] = table.component.isin(exclude)
    ica.exclude = sorted(int(i) for i in exclude)
    cleaned = ica.apply(raw_main.copy())
    return ica, ica_raw, table, cleaned


def save_data(subject, ica, ica_raw, table, raw_main, cleaned):
    cleaned.save(fname(subject, STEP, "raw.fif"), overwrite=True)
    ica.save(fname(subject, STEP, "ica.fif"), overwrite=True)
    table.to_csv(fname(subject, STEP, "iclabel.csv"), index=False)
    # all components, removed ones in red
    figs = ica.plot_components(show=False)
    figs = figs if isinstance(figs, list) else [figs]
    for k, fig in enumerate(figs):
        for ax in fig.axes:
            title = ax.get_title()
            if title.startswith("ICA"):
                i = int(title.replace("ICA", "").split()[0])
                row = table.iloc[i]
                ax.set_title(f"IC{i} {row.label.replace(' artifact', '')}\n{row.probability:.2f}", fontsize=7,
                             color="#c0392b" if row.removed else "black")
        fig.suptitle(f"sub-{subject} · ICA components with ICLabel (red = removed)")
        save_fig(fig, subject, f"05_ica_components{'' if k == 0 else f'_{k}'}")
    # detail plots for every removed component -> check them by eye (WBS 05 checklist)
    for i in ica.exclude:
        fig = ica.plot_properties(ica_raw, picks=[i], show=False)[0]
        fig.suptitle(f"IC{i}: ICLabel = {table.label[i]} ({table.probability[i]:.2f})", fontsize=10)
        save_fig(fig, subject, f"05_ica_props_IC{i:02d}")
    # 8 s of frontal + posterior channels before vs after ICA
    chs = ["Fp1", "Fpz", "Fp2", "Fz", "Cz", "Pz", "PO7", "PO8", "O1", "Oz", "O2"]
    t0 = 100.0
    b, t = raw_main.get_data(picks=chs, tmin=t0, tmax=t0 + 8, return_times=True)
    a = cleaned.get_data(picks=chs, tmin=t0, tmax=t0 + 8)
    fig, ax = plt.subplots(figsize=(10, 5))
    for k, ch in enumerate(chs):
        ax.plot(t, b[k] * 1e6 - 60 * k, color="#c0392b", lw=0.6, label="before ICA" if k == 0 else None)
        ax.plot(t, a[k] * 1e6 - 60 * k, color="#1f3b73", lw=0.7, label="after ICA" if k == 0 else None)
    ax.set_yticks([-60 * k for k in range(len(chs))], chs)
    ax.set_xlabel("Time (s)")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title(f"sub-{subject} · before vs after ICA (removed: {ica.exclude})")
    save_fig(fig, subject, "05_ica_before_after")


def main(subject):
    raw_for_ica, raw_main = load_data(subject)
    ica, ica_raw, table, cleaned = process(subject, raw_for_ica, raw_main)
    save_data(subject, ica, ica_raw, table, raw_main, cleaned)
    removed = table[table.removed]
    log(STEP, subject, f"removed {len(removed)}/{len(table)} components: "
        + ", ".join(f"IC{r.component} {r.label} {r.probability:.2f}" for r in removed.itertuples()))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
