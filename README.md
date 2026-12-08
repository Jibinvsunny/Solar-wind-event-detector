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
src/swevents/    the package: cir.py (CIR detector), cli.py (the swevents command)
tests/           automated tests (synthetic CIR, settings, command line)
docs/            method notes and figures
examples/        plot of one detected CIR
```

## Author

Jibin V. Sunny · licence MIT
