"""
run_pipeline.py — the MASTER script (WBS 06, tip 3): runs the steps in order, looping over subjects.

Usage:
  python run_pipeline.py                         # all steps (1-8) for config.SUBJECTS
  python run_pipeline.py --subjects 001 002      # other subjects
  python run_pipeline.py --steps 5 6 7 8         # only some steps (earlier outputs must exist)
  python run_pipeline.py --cleanup               # afterwards delete large intermediate raw files (step 1, 3, 4)
"""
import argparse
import importlib.util
import time

from config import PROJECT_ROOT, SUBJECTS, DERIV_ROOT
from utils import fname

STEPS = {1: "01_load_events.py", 2: "02_bad_channels.py", 3: "03_filter.py", 4: "04_rereference.py",
         5: "05_ica.py", 6: "06_epochs.py", 7: "07_erp_spn.py", 8: "08_report.py"}


def load_step(filename):
    spec = importlib.util.spec_from_file_location(filename[:-3], PROJECT_ROOT / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description="NeuralFoxes EEG pipeline")
    parser.add_argument("--subjects", nargs="+", default=SUBJECTS)
    parser.add_argument("--steps", nargs="+", type=int, default=list(STEPS))
    parser.add_argument("--cleanup", action="store_true")
    args = parser.parse_args()

    DERIV_ROOT.mkdir(exist_ok=True)
    with open(DERIV_ROOT / "pipeline_log.txt", "a") as logf:
        for subject in args.subjects:                       # the "big loop" lives here, not in the steps
            for step in sorted(args.steps):
                start = time.time()
                load_step(STEPS[step]).main(subject)
                msg = f"{time.strftime('%Y-%m-%d %H:%M')}  sub-{subject}  {STEPS[step]}  {time.time() - start:.0f} s"
                print("   " + msg)
                logf.write(msg + "\n")
            if args.cleanup:
                for step in (1, 3, 4):
                    fname(subject, step, "raw.fif").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
