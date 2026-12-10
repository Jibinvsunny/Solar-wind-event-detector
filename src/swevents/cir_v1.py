"""CIR detector v1: rules taken from Jibin's eye-check of the v0 plots (11 Dec 2026).

How this file is organised
--------------------------
    Section 1  PARAMS: every threshold in one place (tuned on set A, tested on set B)
    Section 2  stream_episodes(): where a high-speed stream starts (speed rule)
    Section 3  find_compression(): start and end of the compressed region
    Section 4  event_features(): the numbers used to accept or reject an event
    Section 5  classify(): accept / reject with a reason, and mark CME-like cases
    Section 6  detect_cirs_v1(): runs sections 2 to 5 over a whole hourly table

The rules, in Jibin's words (summarised)
----------------------------------------
    Speed     V above 500 km/s for at least 90 % of a 6-h window, or V above
              450 km/s for 6 h with a stream above 500 km/s following.
              A slow (gradual) rise of V is fine. V below ~450 km/s: reject.
    Start     where density / total pressure rise abruptly, about twice the
              average of the 6 h before, and keep rising; |B| rises there too.
    End       where |B| comes back to the level before the event, or where
              pressure drops suddenly.
    |B|       must rise by at least ~50 % over the level before.
    IMF       components must be more disturbed (fluctuating, compressed)
              inside the event than before it. Smooth rotation = magnetic
              cloud (CME), not a CIR.
    Density   lower inside than before, or only a tiny rise: reject.
    Duration  at least about half the thesis average (tunable).

Input: an hourly table (UTC index) with columns V_kms, Np_cm3, T_K, B_nT,
Ptot_nPa, beta, sig_vec (std of the IMF vector within the hour, from 1-min
data), f500 and f450 (fraction of 1-min speeds above 500 / 450 km/s).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# ============================================================================
# SECTION 1: PARAMS
# ============================================================================
PARAMS = dict(
    # speed rule
    win_h=6, frac_fast=0.9, v_fast_col="f500", v_mod_col="f450",
    hss_lookahead_h=30, merge_gap_h=3,
    # where to look for the compression around a stream onset
    search_before_h=30, search_after_h=18, max_back_h=36,
    # start: abrupt rise compared with the 6 h before
    pre_h=6, rise_h=3, p_rise_start=2.0,
    # end: |B| back to the level before, or a sudden pressure drop
    b_end=1.1, p_drop=0.3, min_dur_h=10, max_dur_h=72,
    # acceptance thresholds (ratios to the level before the start), tuned on
    # Jibin's eye labels: set A and set B tuned separately, these values
    # work well on both (see docs/CIR_DETECTOR_V1.md)
    b_ratio=1.2, p_ratio=1.5, n_ratio=0.8, fluct_ratio=1.2, t_ratio=3.0,
    # magnetic-cloud test (smooth, low beta)
    mc_nfluct=0.05, mc_beta=0.3, mc_frac=0.5,
)


def _fwd_mean(s: pd.Series, n: int) -> pd.Series:
    """Mean over [t, t+n) (forward window)."""
    return s[::-1].rolling(n, min_periods=max(1, n - 1)).mean()[::-1]


def _back_mean(s: pd.Series, n: int) -> pd.Series:
    """Mean over [t-n, t) (window that ends just before t)."""
    return s.rolling(n, min_periods=max(1, n - 2)).mean().shift(1)


# ============================================================================
# SECTION 2: stream_episodes() - the speed rule
# ============================================================================
def stream_episodes(h: pd.DataFrame, p: dict = PARAMS) -> pd.DataFrame:
    """Onsets and ends of high-speed-stream episodes.

    A 6-h window passes if >= 90 % of its 1-min speeds are above 500 km/s, or
    >= 90 % are above 450 km/s and the hourly speed reaches 500 km/s within
    the next hss_lookahead_h hours. Passing windows are joined into episodes.
    """
    w = p["win_h"]
    f500 = _fwd_mean(h[p["v_fast_col"]], w)
    f450 = _fwd_mean(h[p["v_mod_col"]], w)
    vmax_ahead = h["V_kms"][::-1].rolling(p["hss_lookahead_h"], min_periods=1).max()[::-1]
    ok = (f500 >= p["frac_fast"]) | ((f450 >= p["frac_fast"]) & (vmax_ahead >= 500))
    # every hour covered by a passing window is "in stream"
    cover = pd.Series(np.convolve(ok.to_numpy(), np.ones(w), "full")[: len(ok)] > 0, index=h.index)
    # join episodes separated by short gaps
    idx = np.flatnonzero(cover.to_numpy())
    if len(idx) == 0:
        return pd.DataFrame(columns=["onset", "end"])
    breaks = np.flatnonzero(np.diff(idx) > p["merge_gap_h"] + 1)
    starts = np.r_[idx[0], idx[breaks + 1]]
    ends = np.r_[idx[breaks], idx[-1]]
    return pd.DataFrame({"onset": h.index[starts], "end": h.index[ends] + pd.Timedelta(hours=1)})


# ============================================================================
# SECTION 3: find_compression() - start and end of the compressed region
# ============================================================================
def find_compression(h: pd.DataFrame, onset, p: dict = PARAMS):
    """(start, end, peak) of the compression next to a stream onset, or None."""
    H1 = pd.Timedelta(hours=1)
    lo, hi = onset - p["search_before_h"] * H1, onset + p["search_after_h"] * H1
    P3 = _fwd_mean(h["Ptot_nPa"], p["rise_h"])
    win = P3.loc[lo:hi]
    if win.notna().sum() < 6:
        return None
    pk = win.idxmax()
    # start: earliest hour before the peak with an abrupt rise (P3 / mean of
    # the 6 h before >= p_rise_start) after which pressure stays raised
    Ppre = _back_mean(h["Ptot_nPa"], p["pre_h"])
    rise = (P3 / Ppre).loc[pk - p["max_back_h"] * H1: pk]
    cand = rise[rise >= p["p_rise_start"]].index
    start = None
    for t in cand:
        seg = P3.loc[t:pk]
        if (seg >= 1.2 * Ppre.loc[t]).mean() >= 0.8:
            start = t
            break
    if start is None:
        start = rise.idxmax() if rise.notna().any() else pk
    # end: first hour after the peak where |B| is back near the level before
    # the start, or pressure has fallen to half its peak
    B3 = _fwd_mean(h["B_nT"], p["rise_h"])
    B0 = h["B_nT"].loc[start - p["pre_h"] * H1: start - H1].mean()
    after = slice(max(pk + 3 * H1, start + p["min_dur_h"] * H1), start + p["max_dur_h"] * H1)
    cond = (B3.loc[after] <= p["b_end"] * B0) | (P3.loc[after] <= p["p_drop"] * P3.loc[pk])
    end = cond[cond].index[0] if cond.any() else None
    if end is None:  # largest pressure drop in the allowed range
        d = P3.loc[after].diff(-3)
        end = d.idxmax() if d.notna().any() else start + p["max_dur_h"] * H1
    return start, end, pk


# ============================================================================
# SECTION 4: event_features() - the numbers used for the decision
# ============================================================================
def event_features(h: pd.DataFrame, start, end, p: dict = PARAMS) -> dict:
    H1 = pd.Timedelta(hours=1)
    pre = h.loc[start - p["pre_h"] * H1: start - H1]
    pre24 = h.loc[start - 24 * H1: start - H1]
    ev = h.loc[start: end - H1]
    aft = h.loc[end: end + 24 * H1]
    nf = h["sig_vec"] / h["B_nT"]
    P3 = _fwd_mean(ev["Ptot_nPa"], 3)
    B3 = _fwd_mean(ev["B_nT"], 3)
    N3 = _fwd_mean(ev["Np_cm3"], 3)
    mc_hour = (nf < p["mc_nfluct"]) & (h["beta"] < p["mc_beta"])

    def r(a, b):
        return float(a / b) if (b is not None and np.isfinite(b) and b > 0) else np.nan

    return dict(
        dur_h=(end - start) / H1,
        p_ratio=r(P3.max(), pre["Ptot_nPa"].mean()),
        b_ratio=r(B3.max(), pre["B_nT"].mean()),
        n_ratio=r(N3.max(), pre["Np_cm3"].mean()),
        n_mean_ratio=r(ev["Np_cm3"].mean(), pre["Np_cm3"].mean()),
        fluct_ratio=r(ev["sig_vec"].median(), pre24["sig_vec"].median()),
        t_ratio=r(ev["T_K"].max(), pre24["T_K"].mean()),
        nfluct_in=float(nf.loc[ev.index].median()),
        beta_in=float(ev["beta"].median()),
        v_pre=float(pre24["V_kms"].median()),
        v_max=float(h["V_kms"].loc[start: end + 12 * H1].max()),
        v_after=float(aft["V_kms"].median()),
        f500_after=float(aft["f500"].mean()),
        mc_frac_in=float(mc_hour.loc[ev.index].mean()),
        mc_frac_after=float(mc_hour.loc[aft.index].mean()),
        coverage=float(ev["V_kms"].notna().mean()),
    )


# ============================================================================
# SECTION 5: classify() - accept / reject, with the reason
# ============================================================================
def classify(f: dict, p: dict = PARAMS) -> tuple[bool, str]:
    reasons = []
    if f["dur_h"] < p["min_dur_h"]:
        reasons.append("short")
    if not f["b_ratio"] >= p["b_ratio"]:
        reasons.append("|B| rise small")
    if not f["p_ratio"] >= p["p_ratio"]:
        reasons.append("pressure rise small")
    if not f["n_ratio"] >= p["n_ratio"]:
        reasons.append("density not raised")
    if not f["fluct_ratio"] >= p["fluct_ratio"]:
        reasons.append("IMF not more disturbed")
    if not f["t_ratio"] >= p["t_ratio"]:
        reasons.append("no temperature rise")
    if f["mc_frac_in"] >= p["mc_frac"]:
        reasons.append("smooth low-beta field (magnetic cloud)")
    return (len(reasons) == 0, "; ".join(reasons))


# ============================================================================
# SECTION 6: detect_cirs_v1() - the whole chain
# ============================================================================
def detect_cirs_v1(h: pd.DataFrame, p: dict = PARAMS, icmes: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row per stream episode with a compression: times, features, decision.

    icmes: optional table of CME intervals (start_utc, end_utc), e.g. the
    Richardson & Cane list. An accepted event that overlaps one is labelled
    "CIR+CME (check)" instead of "CIR", because most such cases turned out to
    be sheaths or magnetic clouds in the eye-check.
    """
    rows = []
    for _, e in stream_episodes(h, p).iterrows():
        c = find_compression(h, e["onset"], p)
        if c is None:
            continue
        start, end, pk = c
        f = event_features(h, start, end, p)
        acc, why = classify(f, p)
        cme_like = f["mc_frac_after"] >= p["mc_frac"]
        in_cme = False
        if icmes is not None and len(icmes):
            in_cme = bool(((icmes["start_utc"] < end) & (icmes["end_utc"] > start)).any())
        label = "rejected" if not acc else ("CIR+CME (check)" if in_cme else "CIR")
        rows.append(dict(start_utc=start, end_utc=end, peak_utc=pk, stream_onset=e["onset"],
                         accepted=acc, label=label, reason=why, overlaps_icme=in_cme,
                         cme_like_after=cme_like, **f))
    out = pd.DataFrame(rows)
    if len(out):  # two episodes can find the same compression
        out = out.sort_values(["start_utc", "accepted"], ascending=[True, False])
        out = out.drop_duplicates("start_utc").reset_index(drop=True)
    return out
