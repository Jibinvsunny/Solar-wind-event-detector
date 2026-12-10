# CIR detector v1 (11 Dec 2026)

v1 turns Jibin's eye-check of the v0 plots ("My Plot analysis", 357 event
pages, 2008–2019) into rules, and tunes their thresholds on his labels.

## What the eye-check said

| Group of pages | Pages | CIR | CIR, no fast stream after | CIR next to a CME | CME (sheath / cloud) | Not a CIR | Unsure |
|---|---|---|---|---|---|---|---|
| Thesis CIRs found by v0 (hits) | 202 | 160 | 10 | 1 | 1 | 21 | 9 |
| Thesis CIRs missed by v0 | 47* | 16 | 0 | 0 | 3 | 25 | 2 |
| Thesis CIRs inside an R&C ICME (mixed) | 41 | 0 | 0 | 1 | 34 | 5 | 1 |
| v0 detections not in the thesis (extras) | 68 | 12 | 0 | 3 | 21 | 30 | 2 |

\* one miss (2010 DOY 138) is not discussed in the document.

So 188 of the 290 thesis CIRs stay CIRs; 38 are CMEs, 51 are not CIRs and 12
are unsure. 15 new CIRs come from the extras.

## The rules (code: `src/swevents/cir_v1.py`)

1. **Speed.** A 6-h window passes when at least 90 % of its 1-min speeds are
   above 500 km/s, or at least 90 % are above 450 km/s and the speed reaches
   500 km/s within the next 30 h. Passing windows make a stream episode.
2. **Start.** Around each stream onset (30 h before to 18 h after) take the
   total-pressure peak. Going back up to 36 h, the start is the earliest hour
   where the 3-h mean pressure is at least twice the mean of the 6 h before,
   and stays raised up to the peak.
3. **End.** The first hour after the peak (and at least 10 h after the start)
   where the 3-h mean |B| is back to 1.1 times its level before the start, or
   pressure has fallen to 30 % of its peak.
4. **Accept** when, compared with the hours before the start: pressure peak
   ≥ 1.5×, |B| peak ≥ 1.2×, density peak ≥ 0.8×, IMF fluctuation (median of the
   hourly std of the 1-min IMF vector) ≥ 1.2×, temperature peak ≥ 3×, and
   duration ≥ 10 h.
5. **CME check.** An accepted event that overlaps a Richardson & Cane ICME
   (disturbance to ICME end) is labelled `CIR+CME (check)`, not `CIR`: in the
   eye-check 47 of the 112 rejected candidates overlapped an ICME, but only 1
   of 193 accepted ones did.

## How the thresholds were chosen

Each candidate was labelled by overlap with the eye-checked intervals
(boundaries as Jibin preferred them: thesis line, detector line or between).
Thresholds were searched on a grid, once on set A (2008, 2010, …, 2018) and
once on set B (2009, 2011, …, 2019), each tested on the other set; the final
values are the ones that work well on both.

| Model | Tested on | Eye CIRs found | Precision (eye-checked detections) |
|---|---|---|---|
| v0 (thesis as reference) | A / B | 82 % / 80 % | 76 % / 74 % |
| v1 rules tuned on A only | B | 76 % | 85 % |
| v1 rules tuned on B only | A | 88 % | 88 % |
| v1 final values | A / B | 92 % / 84 % | 87 % / 83 % |
| v2 logistic regression trained on A | B | 85 % | 81 % |
| v2 logistic regression trained on B | A | 90 % | 89 % |

The "tuned on one set only" rows are the honest test numbers; the final
values were chosen with both sets in view. Boundaries against Jibin's
preferred times: start median −1 h (16–84 %: −4 to +2 h), end median −1.6 h
(−6 to +3 h).

20 v1 CIRs were never eye-checked; they are in `R6_CIR_v1_NEW_to_check.pdf`.
