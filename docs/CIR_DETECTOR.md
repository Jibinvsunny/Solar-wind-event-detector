# CIR detector v0

`swevents.detect_cirs` finds corotating interaction regions (CIRs) in the
cleaned OMNI 1-min data. It is the first part of an automatic CIR / sheath /
magnetic-cloud catalogue for 1995–2026, checked against a hand-made catalogue
of 290 CIRs (2008–2019; Sunny, MSc thesis, IIT Indore 2022; Hajra & Sunny 2022,
*Sol. Phys.* 297:30).

## Criteria

| Column | Criterion (default threshold) | Source |
|---|---|---|
| `hss` | speed after the stream interface exceeds 500 km/s | thesis |
| `b_compression` | IMF magnitude peak ≥ 1.5 × background | thesis (enhanced B0) |
| `density_enhanced` | density peak ≥ 2 × background | thesis (enhanced Nsw) |
| `pdyn_enhanced` | ram-pressure peak ≥ 2 × background | thesis (enhanced Psw) |
| `duration_ok` | 2.75–82.1 h | thesis (range of the 290 CIRs) |
| `speed_rise` | V_max after the SI − V_min before ≥ 100 km/s | stream-interface signature |
| `ptot_peak` | total pressure (B²/2μ0 + NkT) peak ≥ 2 × background | stream-interface signature |
| `density_peak_then_drop` | density peaks before the SI, 6-h mean after it < 0.7 × peak | stream-interface signature |
| `temperature_rise` | median T in 6 h after the SI ≥ 1.3 × median T in 6 h before | stream-interface signature |
| `coverage_ok` | V and B present in ≥ 60 % of the event hours | data quality |

Background = 5-day running median. An event is `accepted` when `hss`,
`speed_rise`, `ptot_peak`, `b_compression`, `duration_ok` and `coverage_ok`
pass; the other four are reported for each event (`n_criteria` counts all ten).
All thresholds are in `CIRSettings`.

The thesis also confirmed each high-speed stream with a coronal hole in SDO/AIA
193 Å images 2–3 days earlier. That step is not automated yet
(`solar_source_checked` is always False).

## How it works

1. Hourly means from the 1-min data (an hour needs ≥ 50 % of its minutes).
2. High-speed streams: 3-h running-mean speed above 500 km/s for ≥ 6 h (ends below 450 km/s).
3. For each stream: slow-wind speed minimum in the 72 h before onset, then the
   total-pressure peak between that minimum and 24 h after onset.
4. CIR edges: the contiguous hours around the peak with total pressure ≥ 1.5 × background.
5. Stream interface: steepest 3-h temperature rise inside the CIR.
6. Overlapping candidates: the one passing more criteria is kept.

## Use

```bash
swevents cir data/processed --start 2008-01-01 --end 2019-12-31 --out cirs_2008_2019.csv
```

```python
from swevents import EVENT_COLUMNS, detect_cirs, CIRSettings
from swda.load import load_clean

df = load_clean("data/processed", "2008-01-01", "2008-12-31", columns=EVENT_COLUMNS)
cirs = detect_cirs(df)                                  # all candidates, with criteria columns
strict = detect_cirs(df, CIRSettings(b_factor=2.0))     # change a threshold
```

![CIR of 8-9 March 2008](figures/cir_2008_03_08.png)

8–9 March 2008: the detector gives 08:00 UT on 8 March to 13:00 UT on 9 March;
the hand-picked interval in the thesis text is 06:56 UT to 12:54 UT
(`examples/plot_cir_event.py`).

## Validation on 2008–2019 (9 Dec 2026)

Reference: 249 pure CIRs of the thesis catalogue (290 minus the 41 that overlap a Richardson & Cane interval from the CME shock to the ICME end). A hit is a thesis CIR that overlaps a detected CIR; an extra is a detection that overlaps no thesis CIR. Detections overlapping one of the 41 mixed events are not scored.

| Years | Hit rate | Precision | Start offset (median, 16–84 %) | End offset (median, 16–84 %) |
|---|---|---|---|---|
| Set A, even years | 101/123 = 82 % | 102/134 = 76 % | +1.2 h (−2.2 to +6.2) | +2.2 h (−2.6 to +9.6) |
| Set B, odd years | 101/126 = 80 % | 101/137 = 74 % | +1.6 h (−2.2 to +9.2) | +0.8 h (−1.8 to +10.4) |
| All | 202/249 = 81 % | 203/271 = 75 % | +1.3 h | +1.4 h |

**Misses (47).** 40 had no high-speed-stream onset: every one exceeds 500 km/s in the 1-min data, but 16 never reach 500 km/s in the 3-h running mean, 7 stay above 500 km/s for less than 6 h, 7 follow an earlier stream without the speed falling below 450 km/s, and 10 for other reasons. 7 had a candidate that failed a required criterion. Relaxing the stream rule to "30-min mean above 500 km/s for 1 h, stream ends below 480 km/s" raises the hit rate to 88 % (set A) and 86 % (set B), but adds extras (precision 71 % and 68 %).

**Extras (68).** 22 lie inside an R&C CME interval (a CME, not a false CIR). The other 46 are in the quick-look PDF for checking by eye; some look like clear CIRs absent from the hand list (e.g. 24–25 Jan 2008).

**Slow-wind ratios of the thesis CIRs** (peak inside the CIR / median of the 24 h before it; all 249):

| Quantity | 5 % | 10 % | 25 % | 50 % |
|---|---|---|---|---|
| Np | 1.24 | 1.49 | 1.96 | 3.07 |
| Pdyn | 1.55 | 1.84 | 2.54 | 3.66 |
| B | 1.34 | 1.57 | 2.02 | 2.85 |
| Ptot | 1.85 | 2.21 | 3.88 | 7.10 |
| Speed rise (km/s) | 114 | 142 | 186 | 245 |

Sets A and B give nearly the same values. Applying the set-A 5 % limits as a confirmation step and testing on set B lowered the hit rate to 74 % while precision stayed at 75 %: the extras are as strongly compressed as the thesis CIRs, so they cannot be removed by these ratios. The eye check of the extras decides how to read them.

## Status

v0, 8 December 2026; validated 9 December 2026. Next: eye check of the 46 extras; a stream rule closer to the hand method (1-min peaks, a new stream after a speed rise without a drop below 450 km/s), tuned on set A and tested on set B; then sheath and magnetic-cloud detectors, and removal of CIR candidates that overlap ICMEs.
