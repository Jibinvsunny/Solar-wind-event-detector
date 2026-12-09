"""Validate the CIR detector against the hand-made thesis catalogue, 2008-2019.

    python scripts/validate_cir_cycle24.py <cleaned 1min folder> <thesis CIR csv> <R&C ICME csv> <output folder>

Steps
-----
1. Hourly means for 2008-2019 from the cleaned 1-min files (one year at a time, to save memory).
2. Run detect_cirs() once on the whole period (all candidates kept).
3. Pure thesis CIRs = thesis CIRs that do not overlap an R&C disturbance-to-ICME-end interval.
4. Match accepted detections with pure CIRs: hits, misses, extras, start/end offsets,
   for set A (even years), set B (odd years) and all years.
5. For every miss: was there a rejected candidate (which required criteria failed)
   or no candidate at all (no high-speed stream onset found)?
6. Slow-wind ratios of the pure thesis CIRs and their percentiles per set.

Outputs (CSV) in the output folder: detections_all_candidates, thesis_cirs_matched,
scores, misses_explained, thesis_ratios, ratio_percentiles; figure offsets_and_ratios.png.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from swda.load import load_clean

from swevents import EVENT_COLUMNS, CIRSettings, detect_cirs, hourly
from swevents.compare import (SET_A, SET_B, match, percentiles, pure_events, read_events,
                              read_rc_icmes, scores, slow_wind_ratios)


def hourly_years(folder, first=2008, last=2019):
    parts = []
    for y in range(first, last + 1):
        df = load_clean(folder, f"{y}-01-01", f"{y}-12-31", columns=EVENT_COLUMNS)
        parts.append(hourly(df, CIRSettings().min_coverage))
        print(f"  {y}: {len(df):,} minutes")
    return pd.concat(parts).sort_index()


def explain_misses(hand, candidates, required):
    rows = []
    for _, m in hand[~hand.hit].iterrows():
        ov = (candidates.start_utc < m.end_utc) & (candidates.end_utc > m.start_utc)
        if ov.any():
            c = candidates[ov].sort_values("n_criteria", ascending=False).iloc[0]
            failed = [k for k in required if not c[k]]
            reason = "rejected candidate: failed " + ", ".join(failed)
        else:
            reason = "no candidate (no high-speed stream onset found)"
        rows.append({"start_utc": m.start_utc, "end_utc": m.end_utc, "reason": reason})
    return pd.DataFrame(rows)


def main(folder, cir_csv, rc_csv, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    print("1. hourly means")
    h = hourly_years(folder)
    print("2. detector")
    s = CIRSettings()
    cand = detect_cirs(h, s, is_hourly=True)
    cand.to_csv(out / "detections_all_candidates.csv", index=False)
    det = cand[cand.accepted].reset_index(drop=True)
    print(f"   {len(cand)} candidates, {len(det)} accepted")

    print("3. pure thesis CIRs")
    thesis = read_events(cir_csv)
    icmes = read_rc_icmes(rc_csv)
    pure = pure_events(thesis, icmes)
    print(f"   {len(thesis)} thesis CIRs, {len(pure)} pure")

    print("4. matching")
    hand, det_m = match(pure, det)
    # Detections that overlap a mixed (CIR+ICME) thesis event are not extras: drop them from scoring
    mixed = thesis[~thesis.start_utc.isin(pure.start_utc)]
    in_mixed = np.array([((mixed.start_utc < e) & (mixed.end_utc > s_)).any()
                         for s_, e in zip(det_m.start_utc, det_m.end_utc)], dtype=bool)
    det_m["overlaps_mixed_thesis_event"] = in_mixed
    sc = scores(hand, det_m[~in_mixed], icmes)
    hand.to_csv(out / "thesis_cirs_matched.csv", index=False)
    det_m.to_csv(out / "detections_accepted_matched.csv", index=False)
    sc.to_csv(out / "scores.csv", index=False)
    print(sc.round(2).to_string(index=False))

    print("5. misses")
    mx = explain_misses(hand, cand, s.required)
    mx.to_csv(out / "misses_explained.csv", index=False)
    print(mx.reason.str.replace(r"failed .*", "failed (see file)", regex=True).value_counts().to_string())

    print("6. slow-wind ratios")
    r = slow_wind_ratios(pure, h)
    r["set"] = np.where(r.start_utc.dt.year.isin(SET_A), "A", "B")
    r.to_csv(out / "thesis_ratios.csv", index=False)
    pc = pd.concat({"A": percentiles(r[r.set == "A"]), "B": percentiles(r[r.set == "B"]),
                    "all": percentiles(r)}, names=["set", "quantity"])
    pc.to_csv(out / "ratio_percentiles.csv")
    print(pc.round(2).to_string())
    return h, cand, det_m, hand, sc, mx, r, pc


if __name__ == "__main__":
    main(*sys.argv[1:5])
