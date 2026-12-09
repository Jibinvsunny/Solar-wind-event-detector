"""Thesis-style pages for every CIR case of the 2008-2019 validation, for checking by eye.

    python scripts/make_event_pages.py <cleaned 1min folder> <thesis CIR csv> <R&C ICME csv> <validation folder> <out folder>

Four PDFs (one page per event, in time order) and one table of all events:

    R6_CIR_MISSES.pdf   pure thesis CIRs the detector did not find          code MISS-yyyy-ddd
    R6_CIR_EXTRAS.pdf   detections that match no thesis CIR                  code EXTRA-yyyy-ddd
    R6_CIR_HITS.pdf     pure thesis CIRs the detector found                  code HIT-yyyy-ddd
    R6_CIR_MIXED.pdf    thesis CIRs that overlap an R&C CME disturbance     code MIXED-yyyy-ddd
    event_list.csv      one row per page: code, type, times, offsets, reason, PDF page

yyyy-ddd = year and day of year of the event start (thesis start; detector start for extras).
A letter is added (b, c) if two events of one type start on the same day.

<validation folder> holds detections_all_candidates.csv from scripts/validate_cir_cycle24.py.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from swda.load import load_clean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from event_pages import PAGE_COLUMNS, event_page  # noqa: E402

from swevents import CIRSettings  # noqa: E402
from swevents.compare import match, pure_events, read_events, read_rc_icmes  # noqa: E402

KINDS = ["MISS", "EXTRA", "HIT", "MIXED"]
PDF_NAMES = {"MISS": "R6_CIR_MISSES.pdf", "EXTRA": "R6_CIR_EXTRAS.pdf",
             "HIT": "R6_CIR_HITS.pdf", "MIXED": "R6_CIR_MIXED.pdf"}


def _ov(s, e, tab):
    return (tab.start_utc < e) & (tab.end_utc > s)


def _doy_str(t):
    return f"{t.year}-{t.dayofyear:03d}"


def _hours(a, b):
    return (a - b) / pd.Timedelta("1h")


def build_event_list(thesis, icmes, cand, required):
    det = cand[cand.accepted].reset_index(drop=True)
    pure = pure_events(thesis, icmes)
    mixed = thesis[~thesis.start_utc.isin(pure.start_utc)].reset_index(drop=True)
    hand, det_m = match(pure, det)
    rows = []
    for _, h in hand.iterrows():
        if h.hit:
            d = det.loc[h.matched_detection]
            rows.append(dict(type="HIT", t_start=h.start_utc, t_end=h.end_utc, d_start=d.start_utc,
                             d_end=d.end_utc, start_offset_h=h.start_offset_h, end_offset_h=h.end_offset_h,
                             criteria_passed=int(d.n_criteria), detail=""))
        else:
            c = cand[_ov(h.start_utc, h.end_utc, cand)]
            if len(c):
                c = c.sort_values("n_criteria", ascending=False).iloc[0]
                failed = [k for k in required if not c[k]]
                detail = "rejected candidate: failed " + ", ".join(failed)
                rows.append(dict(type="MISS", t_start=h.start_utc, t_end=h.end_utc, d_start=c.start_utc,
                                 d_end=c.end_utc, criteria_passed=int(c.n_criteria), detail=detail, rejected=True))
            else:
                rows.append(dict(type="MISS", t_start=h.start_utc, t_end=h.end_utc,
                                 detail="no high-speed stream found by the detector"))
    in_mixed = np.array([_ov(s, e, mixed).any() for s, e in zip(det_m.start_utc, det_m.end_utc)], dtype=bool)
    for _, d in det_m[(~det_m.matched) & (~in_mixed)].iterrows():
        cme = _ov(d.start_utc, d.end_utc, icmes).any()
        rows.append(dict(type="EXTRA", d_start=d.start_utc, d_end=d.end_utc, criteria_passed=int(d.n_criteria),
                         inside_rc_cme=bool(cme),
                         detail=(f"V {d.v_min_kms:.0f} to {d.v_max_kms:.0f} km/s, Np peak {d.np_peak_cm3:.0f} cm-3, "
                                 f"|B| peak {d.b_peak_nT:.0f} nT" + (", inside an R&C CME" if cme else ""))))
    for _, m in mixed.iterrows():
        dd = det[_ov(m.start_utc, m.end_utc, det)]
        r = dict(type="MIXED", t_start=m.start_utc, t_end=m.end_utc, inside_rc_cme=True,
                 detail="thesis CIR overlapping an R&C CME disturbance")
        if len(dd):
            d = dd.iloc[0]
            r.update(d_start=d.start_utc, d_end=d.end_utc, criteria_passed=int(d.n_criteria),
                     start_offset_h=_hours(d.start_utc, m.start_utc), end_offset_h=_hours(d.end_utc, m.end_utc))
        rows.append(r)
    ev = pd.DataFrame(rows)
    ev["event_start"] = ev.t_start.where(ev.t_start.notna(), ev.d_start)
    ev = ev.sort_values(["type", "event_start"]).reset_index(drop=True)
    codes = []
    for (k, day), g in ev.groupby([ev.type, ev.event_start.map(_doy_str)], sort=False):
        for i, _ in enumerate(g.index):
            codes.append((g.index[i], f"{k}-{day}" + ("" if i == 0 else "bcdef"[i - 1])))
    ev.loc[[i for i, _ in codes], "code"] = [c for _, c in codes]
    ev["pdf_page"] = ev.groupby("type").cumcount() + 1
    ev["pdf"] = ev.type.map(PDF_NAMES)
    return ev


def explain_streams(ev, folder):
    """For misses without a candidate: 1-min peak speed, minutes above 500 km/s, lowest speed before."""
    for i, r in ev[(ev.type == "MISS") & ev.d_start.isna()].iterrows():
        d = load_clean(folder, str((r.t_start - pd.Timedelta("3D")).date()),
                       str((r.t_end + pd.Timedelta("1D")).date()), columns=["time_utc", "V_kms"]).V_kms
        after = d.loc[r.t_start:r.t_end + pd.Timedelta("1D")]
        v3 = d.rolling("3h", min_periods=60).mean().loc[r.t_start:r.t_end + pd.Timedelta("1D")]
        before = d.loc[r.t_start - pd.Timedelta("3D"):r.t_start].rolling("3h", min_periods=60).mean().min()
        ev.at[i, "detail"] = (f"no stream found: 1-min V max {after.max():.0f} km/s, {int((after > 500).sum())} min above 500, "
                              f"3-h mean max {v3.max():.0f} km/s, lowest 3-h mean in 3 days before {before:.0f} km/s")
    return ev


def title_lines(r):
    fmt = lambda t: f"{t:%Y-%m-%d %H:%M} (DOY {t.dayofyear + (t.hour + t.minute / 60) / 24:.2f})"
    if r.type == "EXTRA":
        title = f"{r.code}  ·  detector {fmt(r.d_start)} to {fmt(r.d_end)}"
        sub = f"Not in the thesis list · {r.detail} · criteria passed {int(r.criteria_passed)}/10"
    else:
        title = f"{r.code}  ·  thesis CIR {fmt(r.t_start)} to {fmt(r.t_end)}"
        if pd.notna(r.get("d_start")):
            sub = f"Detector {r.d_start:%Y-%m-%d %H:%M} to {r.d_end:%Y-%m-%d %H:%M} UT"
            if pd.notna(r.get("start_offset_h")):
                sub += f" · start {r.start_offset_h:+.1f} h, end {r.end_offset_h:+.1f} h"
            if pd.notna(r.get("criteria_passed")):
                sub += f" · criteria passed {int(r.criteria_passed)}/10"
            if r.type in ("MISS", "MIXED"):
                sub += f" · {r.detail}"
        else:
            sub = r.detail
    return title, sub


def main(folder, cir_csv, rc_csv, val_dir, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    thesis = read_events(cir_csv)
    icmes = read_rc_icmes(rc_csv)
    cand = pd.read_csv(Path(val_dir) / "detections_all_candidates.csv")
    for c in ("start_utc", "end_utc", "si_utc", "ptot_peak_utc", "hss_onset_utc"):
        cand[c] = pd.to_datetime(cand[c], utc=True)
    ev = build_event_list(thesis, icmes, cand, CIRSettings().required)
    ev = explain_streams(ev, folder)
    ev.drop(columns=["event_start"]).to_csv(out / "event_list.csv", index=False)
    print(ev.type.value_counts().to_string())

    accepted = cand[cand.accepted]
    th_all = list(zip(thesis.start_utc, thesis.end_utc))
    det_all = list(zip(accepted.start_utc, accepted.end_utc))
    ic_all = list(zip(icmes.start_utc, icmes.end_utc))
    pdfs = {k: PdfPages(out / PDF_NAMES[k]) for k in KINDS}
    ev["event_start"] = ev.t_start.where(ev.t_start.notna(), ev.d_start)
    for year in sorted(ev.event_start.dt.year.unique()):
        d = load_clean(folder, f"{year - 1}-12-25", f"{year + 1}-01-07", columns=PAGE_COLUMNS)
        print(f"  {year}: {len(d):,} minutes")
        for k in KINDS:
            for _, r in ev[(ev.type == k) & (ev.event_start.dt.year == year)].iterrows():
                title, sub = title_lines(r)
                thes = (r.t_start, r.t_end) if pd.notna(r.t_start) else None
                det = (r.d_start, r.d_end) if pd.notna(r.get("d_start")) else None
                event_page(pdfs[k], d, title, sub, thesis=thes, detected=det, icmes=ic_all,
                           other_thesis=th_all, other_detected=det_all)
    for p in pdfs.values():
        p.close()
    return ev


if __name__ == "__main__":
    main(*sys.argv[1:6])
