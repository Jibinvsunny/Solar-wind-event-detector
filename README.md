# Solar-wind event detector

Automatic detection of solar-wind structures in cleaned OMNI 1-minute data, building a 1995–2026 catalogue of **corotating interaction regions (CIRs)**, **interplanetary sheaths** and **magnetic clouds**.

> **Status:** CIR detector v0 (8 Dec 2026). Sheath and magnetic-cloud detectors are next. Research project R6 of Jibin V. Sunny.

## How it fits with the data pipeline

The data are cleaned by a separate project, [Solar-wind-data-analyzer](https://github.com/Jibinvsunny/Solar-wind-data-analyzer) (package `swda`): it turns NASA's raw OMNI 1-minute files into quality-flagged 1-min, 5-min and hourly data. This repository only **reads** those cleaned files (`swda.load.load_clean`) and finds events in them.

```
NASA OMNI raw files ──> swda (clean, flag, derive) ──> cleaned files ──> swevents (find CIRs, sheaths, MCs) ──> event catalogue
```

## CIR detector v0

The criteria follow the hand-made catalogue of 290 CIRs (2008–2019) in the MSc thesis of J. V. Sunny (IIT Indore, 2022; Hajra & Sunny 2022, Sol. Phys. 297:30): a high-speed stream above 500 km/s, with enhanced density, ram pressure and magnetic field between the slow wind and the stream. Standard stream-interface signatures (Jian et al. 2006) are added as separate, reported criteria. Every candidate gets one True/False column per criterion, so the result can be compared criterion by criterion with the hand-made list. Details: [docs/CIR_DETECTOR.md](docs/CIR_DETECTOR.md).

![CIR of 8-9 March 2008](docs/figures/cir_2008_03_08.png)

## Validation on solar cycle 24 (9 Dec 2026)

Detector v0 was compared with 249 "pure" CIRs from the hand-made thesis catalogue (290 CIRs, 2008–2019, minus 41 that overlap a Richardson & Cane CME disturbance). Even and odd years are scored separately, so each half covers every phase of the solar cycle.

| Years | Thesis CIRs | Found | Hit rate | Detections | Extra detections (inside a CME) | Precision |
|---|---|---|---|---|---|---|
| Even (2008, 2010 … 2018) | 123 | 101 | 82 % | 134 | 32 (9) | 76 % |
| Odd (2009, 2011 … 2019) | 126 | 101 | 80 % | 137 | 36 (13) | 74 % |
| All | 249 | 202 | 81 % | 271 | 68 (22) | 75 % |

Detected start and end times are a median 1.3 h and 1.4 h later than the hand-picked times. Most misses (40 of 47) are streams that exceed 500 km/s only briefly or start before the speed has dropped from the previous stream; the extras still need checking by eye, since some look like real CIRs absent from the hand list. Details: [docs/CIR_DETECTOR.md](docs/CIR_DETECTOR.md).

![Start and end offsets of the detected CIRs](docs/figures/cir_v0_offsets_2008_2019.png)

```bash
python scripts/validate_cir_cycle24.py <cleaned 1min folder> <thesis CIR csv> <R&C ICME csv> <output folder>
```

## CIR detector v1 (11 Dec 2026)

v1 (`swevents.cir_v1`) uses the rules that came out of checking every v0
validation case by eye: 188 of the 290 thesis CIRs stay CIRs, 38 turned out to
be CMEs and 15 new CIRs were found among the extra detections. Against these
eye labels v1 finds 92 % (set A) and 84 % (set B) of the CIRs, with 87 % and
83 % precision. Details: `docs/CIR_DETECTOR_V1.md`.

## Usage

```bash
pip install -e .            # also installs swda from GitHub
swevents cir path/to/cleaned/1min --start 2008-01-01 --end 2019-12-31 --out cirs_2008_2019.csv
```

```python
from swda.load import load_clean
from swevents import EVENT_COLUMNS, detect_cirs, CIRSettings

df = load_clean("path/to/cleaned/1min", "2008-01-01", "2008-12-31", columns=EVENT_COLUMNS)
cirs = detect_cirs(df)                                  # all candidates, with criteria columns
```

## Layout

```
src/swevents/    the package: cir.py (CIR detector), compare.py (validation against a catalogue), cli.py (the swevents command)
tests/           automated tests (synthetic CIR, matching and ratios, settings, command line)
scripts/         validation runs (validate_cir_cycle24.py)
docs/            method notes and figures
examples/        plot of one detected CIR; quick-look PDF of many events
```

## Author

Jibin V. Sunny · licence MIT
