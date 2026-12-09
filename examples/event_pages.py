"""Thesis-style event pages: one page per event, hand-made and detected intervals together.

Layout follows Figure 3.1 of the MSc thesis (Sunny 2022): 1-min data against day of year,
panels Vsw, Nsw, Psw, Tsw, plasma beta, IMF (B0, Bx, By, Bz), AE, SYM-H.

    Blue shading      the CIR in the thesis catalogue
    Orange bar + dashed lines   the interval found by the detector (start, end)
    Grey bar          a Richardson & Cane CME disturbance (shock to ICME end)

The page title says what the event is: HIT (both), MISS (thesis only) or EXTRA (detector only),
with the start/end offsets and the criteria the detector passed or failed.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

THESIS_BLUE = "#3b3bd6"
DET_ORANGE = "#f47230"
GREY = "#9c9c9c"
INK, MUTED = "#191919", "#666666"
IMF_COLORS = {"B_nT": "#191919", "Bx_nT": "#2f6fdf", "By_gsm_nT": "#1f9e3a", "Bz_gsm_nT": "#e0352b"}

PANELS = [
    ("V_kms", "V$_{sw}$\n[km s$^{-1}$]", False),
    ("Np_cm3", "N$_{sw}$\n[cm$^{-3}$]", False),
    ("Pdyn_nPa", "P$_{sw}$\n[nPa]", False),
    ("T_K", "T$_{sw}$\n[K]", True),
    ("beta", "$\\beta$", True),
    ("IMF", "IMF\n[nT]", False),
    ("AE_nT", "AE\n[nT]", False),
    ("SYMH_nT", "SYM-H\n[nT]", False),
]
PAGE_COLUMNS = ["time_utc", "V_kms", "Np_cm3", "Pdyn_nPa", "T_K", "beta", "beta_p", "B_nT",
                "Bx_nT", "By_gsm_nT", "Bz_gsm_nT", "AE_nT", "SYMH_nT"]


def _doy(t: pd.DatetimeIndex, year: int) -> np.ndarray:
    """Fractional day of year (1.0 = 1 Jan 00:00), counted from the given year."""
    return ((t - pd.Timestamp(year=year, month=1, day=1, tz="UTC")) / pd.Timedelta("1D")).to_numpy() + 1.0


def event_page(pdf, d: pd.DataFrame, title: str, subtitle: str, thesis=None, detected=None,
               icmes=(), pad_days: float = 2.0, other_thesis=(), other_detected=()):
    """One page. thesis / detected: (start, end) or None; icmes, other_*: lists of (start, end).

    other_thesis / other_detected are neighbouring events inside the window, drawn lighter
    (light blue shade, light orange bar) so the page shows everything around the event.
    """
    spans = [x for x in (thesis, detected) if x is not None]
    t0 = min(s for s, _ in spans) - pd.Timedelta(days=pad_days)
    t1 = max(e for _, e in spans) + pd.Timedelta(days=pad_days)
    w = d.loc[t0:t1]
    year = t0.year
    x = _doy(w.index, year)
    fig, axes = plt.subplots(len(PANELS), 1, figsize=(8.27, 11.69), sharex=True,
                             gridspec_kw={"hspace": 0.08})
    for ax, (col, label, log) in zip(axes, PANELS):
        if col == "IMF":
            for c, colr in IMF_COLORS.items():
                if c in w:
                    ax.plot(x, w[c], color=colr, lw=0.5 if c != "B_nT" else 0.8)
            ax.axhline(0, color=MUTED, lw=0.4)
            ax.text(0.99, 0.95, "B$_0$  B$_x$  B$_y$  B$_z$", transform=ax.transAxes, ha="right", va="top", fontsize=7)
        else:
            src = col if col in w else ("beta_p" if col == "beta" else None)
            if src:
                y = w[src].where(w[src] > 0) if log else w[src]
                ax.plot(x, y, color=INK, lw=0.5)
        if log:
            ax.set_yscale("log")
        for s, e in other_thesis:
            if e > t0 and s < t1 and (s, e) != thesis:
                ax.axvspan(*_doy(pd.DatetimeIndex([max(s, t0), min(e, t1)]), year), color=THESIS_BLUE, alpha=0.10, lw=0)
        for s, e in other_detected:
            if e > t0 and s < t1 and (s, e) != detected:
                a, b = _doy(pd.DatetimeIndex([max(s, t0), min(e, t1)]), year)
                ax.axvspan(a, b, ymin=0.93, ymax=1.0, color=DET_ORANGE, alpha=0.35, lw=0)
        if thesis is not None:
            ax.axvspan(*_doy(pd.DatetimeIndex(thesis), year), color=THESIS_BLUE, alpha=0.30, lw=0)
        if detected is not None:
            a, b = _doy(pd.DatetimeIndex(detected), year)
            ax.axvline(a, color=DET_ORANGE, lw=1.1, ls="--")
            ax.axvline(b, color=DET_ORANGE, lw=1.1, ls="--")
            ax.axvspan(a, b, ymin=0.93, ymax=1.0, color=DET_ORANGE, lw=0)
        for s, e in icmes:
            if e > t0 and s < t1:
                a, b = _doy(pd.DatetimeIndex([max(s, t0), min(e, t1)]), year)
                ax.axvspan(a, b, ymin=0.0, ymax=0.06, color=GREY, lw=0)
        ax.set_ylabel(label, fontsize=8, color=INK, rotation=90)
        ax.tick_params(labelsize=7, colors=MUTED, direction="in", top=True, right=True)
        ax.grid(color="#eeeeee", lw=0.4)
    axes[-1].set_xlabel(f"Day of year {year} [UT]", fontsize=9, color=INK)
    axes[-1].set_xlim(x[0], x[-1])
    fig.align_ylabels(axes)
    fig.text(0.07, 0.975, title, fontsize=11, color=INK, weight="bold")
    import textwrap
    fig.text(0.07, 0.962, "\n".join(textwrap.wrap(subtitle, 125)[:2]), fontsize=7.5, color=MUTED, va="top")
    fig.text(0.07, 0.938, "Blue shade: thesis CIR · orange bar + dashed lines: detector · lighter colours: neighbouring events\n"
             "Grey bar: R&C CME (shock to ICME end) · IMF: B0 black, Bx blue, By green, Bz red", fontsize=6.5, color=MUTED, va="top")
    fig.subplots_adjust(left=0.12, right=0.97, top=0.91, bottom=0.05)
    pdf.savefig(fig)
    plt.close(fig)


def _fmt(t):
    return f"{t:%Y-%m-%d %H:%M} (DOY {t.dayofyear + (t.hour + t.minute / 60) / 24:.2f})"


def describe(kind, thesis=None, det_row=None, required=()):
    """Title and subtitle text for a page."""
    if kind == "HIT":
        ds = (det_row.start_utc - thesis[0]) / pd.Timedelta("1h")
        de = (det_row.end_utc - thesis[1]) / pd.Timedelta("1h")
        title = f"HIT  ·  thesis CIR {_fmt(thesis[0])} to {_fmt(thesis[1])}"
        sub = (f"Detector {det_row.start_utc:%Y-%m-%d %H:%M} to {det_row.end_utc:%Y-%m-%d %H:%M} UT · "
               f"start {ds:+.1f} h, end {de:+.1f} h · criteria passed {int(det_row.n_criteria)}/10")
    elif kind == "MISS":
        title = f"MISS  ·  thesis CIR {_fmt(thesis[0])} to {_fmt(thesis[1])}"
        if det_row is not None:
            failed = [k for k in required if not det_row[k]]
            sub = "Detector found a candidate but rejected it: failed " + ", ".join(failed)
        else:
            sub = "Detector found no high-speed stream here"
    else:
        title = f"EXTRA  ·  detector {_fmt(det_row.start_utc)} to {_fmt(det_row.end_utc)}"
        sub = (f"Not in the thesis list · V {det_row.v_min_kms:.0f} → {det_row.v_max_kms:.0f} km/s · "
               f"Np peak {det_row.np_peak_cm3:.0f} cm-3 · |B| peak {det_row.b_peak_nT:.0f} nT · "
               f"criteria passed {int(det_row.n_criteria)}/10")
    return title, sub


def build(pdf_path, d, pages, icmes=()):
    """pages: list of dicts with keys kind, thesis (tuple or None), det (row or None), required."""
    with PdfPages(pdf_path) as pdf:
        for p in pages:
            title, sub = describe(p["kind"], p.get("thesis"), p.get("det"), p.get("required", ()))
            det = p.get("det")
            event_page(pdf, d, title, sub, thesis=p.get("thesis"),
                       detected=(det.start_utc, det.end_utc) if det is not None else None, icmes=icmes)
