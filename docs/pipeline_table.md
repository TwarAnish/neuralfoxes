# Pipeline comparison: authors vs NeuralFoxes

Match: **=** same as authors · **≈** approximation · **≠** different on purpose.
Marked with **(new in M3)** = changed or decided while implementing, compared to our Milestone 2 plan.

| Step | Authors (Karakashevska et al., 2025) | NeuralFoxes | Match | Why |
|---|---|---|---|---|
| Software | EEGLAB / MATLAB 2023b | MNE-Python 1.13 | ≠ | Free, used in the course |
| Events | Triggers from the recording | Triggers from the BDF Status channel **(new in M3)** | = | The `events.tsv` files on OpenNeuro are placeholders |
| Channels | 64 EEG (+ external) | 64 EEG, 8 flat EXG channels dropped | = | EXG channels contain no signal in this dataset |
| Bad channels | Picked by eye (variance), interpolated | PyPREP (automatic), on a 1 Hz copy **(new in M3)**, interpolated | ≠ | Reproducible; PyPREP expects high-passed data |
| Filter | 25 Hz low-pass only | 0.1 Hz high-pass + 30 Hz low-pass | ≠ | Removes the large slow drift; 30 Hz also removes 50 Hz mains, so no notch |
| Resampling | 256 Hz | 256 Hz | = | Same |
| Reference | Average | Average | = | Same; ICLabel expects it |
| ICA | ICA + ADJUST, per block | Picard (extended) on all 4 blocks, 1–100 Hz copy **(new in M3)** + ICLabel (> 80 %, not brain/other) | ≠ | Current standard; ICLabel was trained on 1–100 Hz data; same cleaning for every condition |
| ICA check | ADJUST, automatic | ICLabel + manual check of every removed component **(new in M3)** | ≠ | WBS 05: "when in doubt, keep it" |
| Epochs | −500 to 700 ms | −500 to 700 ms | = | Same |
| Baseline | −200 to 0 ms | −200 to 0 ms | = | Same |
| Bad epochs | ±100 µV threshold | Autoreject (local, data-driven) | ≠ | Learns a threshold per channel |
| Exclusion | < 80 % accuracy or < 50 % trials left | < 50 % trials left only | ≈ | Responses are not in the dataset, so accuracy cannot be checked |
| SPN measure | Sym − asym, 300–600 ms, 14 posterior electrodes | Same | = | This is what we replicate |
| Statistics | One-sided t-tests + 2×2 ANOVA | Paired t-tests + same 0.35 µV equivalence test | ≈ | Professor's advice; for 1-df effects F = t² |
