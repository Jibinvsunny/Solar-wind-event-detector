"""Compare detected events with a hand-made catalogue (validation of R6).

How this file is organised
--------------------------
    Section 1  Reading catalogues: hand-made events and Richardson & Cane ICMEs
    Section 2  pure_events(): drop hand events that overlap an ICME
    Section 3  match(): hits, misses and extra detections, with time offsets
    Section 4  scores(): hit rate, precision and offsets per group of years
    Section 5  slow_wind_ratios(): how strong each hand event is compared
               with the slow wind just before it (for step-2 thresholds)

Definitions used throughout
---------------------------
    hit      a hand event that overlaps at least one detected event
    miss     a hand event that overlaps no detected event
    extra    a detected event that overlaps no hand event
    offset   detected time minus hand time, in hours (positive = detector later)

Hand-picked start and end times differ between people by hours, so a hit only
needs the two intervals to overlap; the offsets are reported separately.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Two alternating-year sets, so each contains every phase of solar cycle 24
# (decision of 8 Dec 2026): tune on one, test on the other, then swap.
SET_A = (2008, 2010, 2012, 2014, 2016, 2018)
SET_B = (2009, 2011, 2013, 2015, 2017, 2019)


# ============================================================================
# SECTION 1: Reading catalogues
# ----------------------------------------------------------------------------
# What this section is for:
#   Brings the hand-made list and the Richardson & Cane (R&C) ICME list into
#   one simple form: a table with start_utc and end_utc as UTC times.
#
# How it works:
#   read_events() reads any CSV with start and end columns (names can be
#   given). read_rc_icmes() takes the R&C table and uses the disturbance time
#   (the shock, i.e. the start of the sheath) to the ICME end, so the sheath
#   counts as part of the CME disturbance.
# ============================================================================

def read_events(path, start_col: str = "start_utc", end_col: str = "end_utc") -> pd.DataFrame:
    """A catalogue CSV as a table with UTC start_utc / end_utc (other columns kept)."""
    df = pd.read_csv(path)
    df["start_utc"] = pd.to_datetime(df[start_col], utc=True)
    df["end_utc"] = pd.to_datetime(df[end_col], utc=True)
    return df.sort_values("start_utc").reset_index(drop=True)


def read_rc_icmes(path) -> pd.DataFrame:
    """Richardson & Cane ICMEs as intervals from the disturbance (shock) to the ICME end."""
    rc = pd.read_csv(path)
    start = pd.to_datetime(rc["disturbance_utc"], utc=True)
    start = start.fillna(pd.to_datetime(rc["icme_start_utc"], utc=True))
    out = rc.copy()
    out["start_utc"] = start
    out["end_utc"] = pd.to_datetime(rc["icme_end_utc"], utc=True)
    return out.dropna(subset=["start_utc", "end_utc"]).sort_values("start_utc").reset_index(drop=True)


def _overlaps(a_start, a_end, b: pd.DataFrame) -> np.ndarray:
    """Boolean array: which rows of b overlap the interval [a_start, a_end)."""
    return ((b["start_utc"] < a_end) & (b["end_utc"] > a_start)).to_numpy()


# ============================================================================
# SECTION 2: pure_events() - hand events that do not overlap an ICME
# ----------------------------------------------------------------------------
# What this section is for:
#   A CIR that overlaps a CME disturbance is a mixed event. Mixed events are
#   left out of training and testing (they stay in the final catalogue,
#   labelled "mixed").
#
# How it works:
#   Marks every hand event that overlaps any R&C interval (disturbance to
#   ICME end) and returns the rest. With the thesis list this leaves
#   249 of 290 CIRs (41 mixed).
# ============================================================================

def pure_events(events: pd.DataFrame, icmes: pd.DataFrame) -> pd.DataFrame:
    mixed = np.array([_overlaps(s, e, icmes).any() for s, e in zip(events.start_utc, events.end_utc)],
                     dtype=bool)
    out = events.copy()
    out["overlaps_icme"] = mixed
    return out[~mixed].reset_index(drop=True)


# ============================================================================
# SECTION 3: match() - hits, misses and extra detections
# ----------------------------------------------------------------------------
# What this section is for:
#   Pairs each hand event with the detected event that overlaps it most.
#
# How it works:
#   For every hand event, all detected events that overlap it are found; the
#   one with the longest overlap is its match. The hand table gets columns
#   hit, matched index, start/end offsets (hours). The detected table gets a
#   column matched (True if it overlaps any hand event); the others are
#   extras.
# ============================================================================

def match(hand: pd.DataFrame, detected: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    hand = hand.copy()
    det = detected.copy().reset_index(drop=True)
    hit, idx, d_start, d_end = [], [], [], []
    det_matched = np.zeros(len(det), dtype=bool)
    for s, e in zip(hand.start_utc, hand.end_utc):
        ov = _overlaps(s, e, det) if len(det) else np.zeros(0, dtype=bool)
        if ov.any():
            cand = det[ov]
            length = (np.minimum(cand.end_utc, e) - np.maximum(cand.start_utc, s)).dt.total_seconds()
            j = length.idxmax()
            det_matched[ov] = True
            hit.append(True)
            idx.append(j)
            d_start.append((det.at[j, "start_utc"] - s) / pd.Timedelta("1h"))
            d_end.append((det.at[j, "end_utc"] - e) / pd.Timedelta("1h"))
        else:
            hit.append(False)
            idx.append(-1)
            d_start.append(np.nan)
            d_end.append(np.nan)
    hand["hit"] = hit
    hand["matched_detection"] = idx
    hand["start_offset_h"] = d_start
    hand["end_offset_h"] = d_end
    det["matched"] = det_matched
    return hand, det


# ============================================================================
# SECTION 4: scores() - hit rate, precision and offsets per set of years
# ----------------------------------------------------------------------------
# What this section is for:
#   One row of numbers per group of years (set A, set B, all), so the even
#   and odd years can be compared.
#
# How it works:
#   hit_rate  = hits / hand events
#   precision = matched detections / all detections (extras lower it)
#   offsets   = median and 16-84 % range of start and end offsets of hits
#   Extras that overlap an R&C ICME are counted separately: they are CME
#   events, not false CIRs from quiet wind.
# ============================================================================

def scores(hand: pd.DataFrame, det: pd.DataFrame, icmes: pd.DataFrame | None = None,
           groups: dict | None = None) -> pd.DataFrame:
    groups = groups or {"set A (even years)": SET_A, "set B (odd years)": SET_B,
                        "all 2008-2019": SET_A + SET_B}
    rows = []
    for name, years in groups.items():
        h = hand[hand.start_utc.dt.year.isin(years)]
        d = det[det.start_utc.dt.year.isin(years)]
        extras = d[~d.matched]
        extra_icme = (sum(_overlaps(s, e, icmes).any() for s, e in zip(extras.start_utc, extras.end_utc))
                      if icmes is not None else np.nan)
        hits = h[h.hit]
        rows.append({
            "years": name,
            "hand_events": len(h),
            "hits": int(h.hit.sum()),
            "misses": int((~h.hit).sum()),
            "hit_rate": h.hit.mean() if len(h) else np.nan,
            "detections": len(d),
            "matched_detections": int(d.matched.sum()),
            "extras": len(extras),
            "extras_in_icme": extra_icme,
            "precision": d.matched.mean() if len(d) else np.nan,
            "start_offset_median_h": hits.start_offset_h.median(),
            "start_offset_p16_h": hits.start_offset_h.quantile(0.16),
            "start_offset_p84_h": hits.start_offset_h.quantile(0.84),
            "end_offset_median_h": hits.end_offset_h.median(),
            "end_offset_p16_h": hits.end_offset_h.quantile(0.16),
            "end_offset_p84_h": hits.end_offset_h.quantile(0.84),
        })
    return pd.DataFrame(rows)


# ============================================================================
# SECTION 5: slow_wind_ratios() - strength of each hand event
# ----------------------------------------------------------------------------
# What this section is for:
#   Step 2 of the framework confirms a candidate with limits set from the
#   hand events: how much stronger is the CIR than the slow wind before it?
#   This measures that for every hand event, so the limits can be set at the
#   lower end (5-10th percentile) of the thesis CIRs.
#
# How it works (hourly data):
#   slow wind = median of the 24 hours before the hand start
#   ratio     = peak inside [start, end] / slow-wind median, for Np, Pdyn, B, Ptot
#   speed     = minimum V in the 24 h before the start, maximum V from the
#               start to 24 h after the end, and their difference
#   T ratio   = median T in the second half of the event / slow-wind median
#   duration  = end - start in hours
# ============================================================================

RATIO_VARS = ["Np_cm3", "Pdyn_nPa", "B_nT", "Ptot_nPa"]


def slow_wind_ratios(hand: pd.DataFrame, h: pd.DataFrame, before_h: int = 24) -> pd.DataFrame:
    rows = []
    one_day = pd.Timedelta(hours=before_h)
    for s, e in zip(hand.start_utc, hand.end_utc):
        pre = h.loc[s - one_day:s - pd.Timedelta("1h")]
        ev = h.loc[s:e]
        mid = s + (e - s) / 2
        r = {"start_utc": s, "end_utc": e, "duration_h": (e - s) / pd.Timedelta("1h"),
             "coverage": ev["V_kms"].notna().mean() if len(ev) else 0.0}
        for c in RATIO_VARS:
            base = pre[c].median()
            r[f"{c}_slow"] = base
            r[f"{c}_peak"] = ev[c].max()
            r[f"{c}_ratio"] = ev[c].max() / base if base and base > 0 else np.nan
        r["V_min_before_kms"] = pre["V_kms"].min()
        r["V_max_after_kms"] = h.loc[s:e + one_day, "V_kms"].max()
        r["dV_kms"] = r["V_max_after_kms"] - r["V_min_before_kms"]
        t_base = pre["T_K"].median()
        r["T_ratio"] = h.loc[mid:e, "T_K"].median() / t_base if t_base and t_base > 0 else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def percentiles(ratios: pd.DataFrame, cols: list[str] | None = None,
                q=(0.05, 0.10, 0.25, 0.50)) -> pd.DataFrame:
    """Percentiles of each ratio column (rows = quantity, columns = percentile)."""
    cols = cols or [f"{c}_ratio" for c in RATIO_VARS] + ["dV_kms", "V_max_after_kms", "T_ratio", "duration_h"]
    t = ratios[cols].quantile(list(q)).T
    t.columns = [f"p{int(round(x * 100)):02d}" for x in q]
    t["n"] = ratios[cols].notna().sum()
    return t
