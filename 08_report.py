"""
08_report.py — collect all sanity-check figures and numbers of one subject in one HTML report (WBS 06, tip 5).

Open derivatives/sub-XXX/sub-XXX_report.html in your browser.
"""
import sys

import mne
import pandas as pd

from utils import fname, fig_dir, load_json, subject_dir, log

STEP = 8
SECTIONS = {"01": "1 · Events", "02": "2 · Bad channels", "03": "3 · Filter", "04": "4 · Interpolation & reference",
            "05": "5 · ICA", "06": "6 · Epochs & Autoreject", "07": "7 · ERP / SPN"}


def main(subject):
    report = mne.Report(title=f"NeuralFoxes · sub-{subject}")
    bads = load_json(fname(subject, 2, "bads.json"))
    trials = load_json(fname(subject, 6, "trialcounts.json"))
    ica = pd.read_csv(fname(subject, 5, "iclabel.csv"))
    spn = pd.read_csv(fname(subject, 7, "spn.csv"))
    summary = (f"<h3>Summary</h3><ul>"
               f"<li>Trials found per block: {load_json(fname(subject, 1, 'trialcounts.json'))}</li>"
               f"<li>Bad channels: {bads['bads']} ({bads['percent_bad']} %) — reasons: {bads['reasons']}</li>"
               f"<li>ICA components removed: {int(ica.removed.sum())} of {len(ica)}</li>"
               f"<li>Epochs kept: {trials['epochs_after']} / {trials['epochs_before']} ({trials['percent_kept']} %)</li>"
               f"</ul>{ica.to_html(index=False)}<h3>SPN</h3>{spn.round(3).to_html(index=False)}")
    report.add_html(summary, title="Summary")
    for png in sorted(fig_dir(subject).glob("*.png")):
        report.add_image(png, title=png.stem, section=SECTIONS.get(png.stem[:2], "Other"))
    out = subject_dir(subject) / f"sub-{subject}_report.html"
    report.save(out, overwrite=True, open_browser=False)
    log(STEP, subject, f"report saved: {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "001")
