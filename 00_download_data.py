"""
00_download_data.py — download the dataset from OpenNeuro (only the subjects listed in config.SUBJECTS).

Usage:  python 00_download_data.py            (downloads config.SUBJECTS)
        python 00_download_data.py 001 002    (downloads these subjects)
Needs:  pip install openneuro-py
"""
import sys

import openneuro

from config import BIDS_ROOT, DATASET, SUBJECTS


def main(subjects):
    BIDS_ROOT.mkdir(parents=True, exist_ok=True)
    include = [f"sub-{s}" for s in subjects]
    print(f"Downloading {include} of {DATASET} into {BIDS_ROOT} ...")
    openneuro.download(dataset=DATASET, target_dir=str(BIDS_ROOT), include=include)


if __name__ == "__main__":
    main(sys.argv[1:] or SUBJECTS)
