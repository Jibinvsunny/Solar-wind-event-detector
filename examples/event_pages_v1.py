"""Thesis-style event pages showing three markings at once (v1 review, 11 Dec 2026).

Blue shade      : Jibin's eye-checked interval (or the thesis interval)
Orange bar + -- : detector v0
Purple bar + ·· : detector v1
Grey bar        : Richardson & Cane CME (shock to ICME end)

Same panels as examples/event_pages.py (thesis Fig. 3.1 layout).
"""

from __future__ import annotations

import textwrap

import matplotlib.pyplot as plt
import pandas as pd

from event_pages import GREY, IMF_COLORS, INK, MUTED, PANELS, THESIS_BLUE, DET_ORANGE, _doy

V1_PURPLE = "#7b3294"


def _span(ax, s, e, t0, t1, year, **kw):
    if e > t0 and s < t1:
        a, b = _doy(pd.DatetimeIndex([max(s, t0), min(e, t1)]), year)
        ax.axvspan(a, b, **kw)
        return a, b
    return None


def event_page3(pdf, d, title, lines, eye=None, v0=(), v1=(), icmes=(), other_eye=(), pad_days=2.0,
                centre=None, v1_rejected=()):
    """eye: (start, end) or None; v0, v1: lists of (start, end) inside the window; lines: up to 4 text lines."""
    # the window follows the event itself (blue interval and/or centre), not its neighbours
    spans = [x for x in (eye, centre) if x is not None] or [x for x in [*v0, *v1] if x is not None]
    t0 = min(s for s, _ in spans) - pd.Timedelta(days=pad_days)
    t1 = max(e for _, e in spans) + pd.Timedelta(days=pad_days)
    w = d.loc[t0:t1]
    year = t0.year
    x = _doy(w.index, year)
    fig, axes = plt.subplots(len(PANELS), 1, figsize=(8.27, 11.69), sharex=True, gridspec_kw={"hspace": 0.08})
    for ax, (col, label, log) in zip(axes, PANELS):
        if col == "IMF":
            for c, colr in IMF_COLORS.items():
                if c in w:
                    ax.plot(x, w[c], color=colr, lw=0.5 if c != "B_nT" else 0.8)
            ax.axhline(0, color=MUTED, lw=0.4)
        else:
            src = col if col in w else ("beta_p" if col == "beta" else None)
            if src:
                y = w[src].where(w[src] > 0) if log else w[src]
                ax.plot(x, y, color=INK, lw=0.5)
        if log:
            ax.set_yscale("log")
        for s, e in other_eye:
            if (s, e) != eye:
                _span(ax, s, e, t0, t1, year, color=THESIS_BLUE, alpha=0.10, lw=0)
        if eye is not None:
            _span(ax, *eye, t0, t1, year, color=THESIS_BLUE, alpha=0.30, lw=0)
        for s, e in v0:
            ab = _span(ax, s, e, t0, t1, year, ymin=0.93, ymax=1.0, color=DET_ORANGE, lw=0)
            if ab:
                ax.axvline(ab[0], color=DET_ORANGE, lw=1.0, ls="--")
                ax.axvline(ab[1], color=DET_ORANGE, lw=1.0, ls="--")
        for s, e in v1:
            ab = _span(ax, s, e, t0, t1, year, ymin=0.85, ymax=0.92, color=V1_PURPLE, lw=0)
            if ab:
                ax.axvline(ab[0], color=V1_PURPLE, lw=1.0, ls=":")
                ax.axvline(ab[1], color=V1_PURPLE, lw=1.0, ls=":")
        for s, e in v1_rejected:
            _span(ax, s, e, t0, t1, year, ymin=0.85, ymax=0.92, facecolor="none", edgecolor=V1_PURPLE,
                  hatch="////", lw=0.6)
        for s, e in icmes:
            _span(ax, s, e, t0, t1, year, ymin=0.0, ymax=0.06, color=GREY, lw=0)
        ax.set_ylabel(label, fontsize=8, color=INK)
        ax.tick_params(labelsize=7, colors=MUTED, direction="in", top=True, right=True)
        ax.grid(color="#eeeeee", lw=0.4)
    axes[-1].set_xlabel(f"Day of year {year} [UT]", fontsize=9, color=INK)
    axes[-1].set_xlim(x[0], x[-1])
    fig.align_ylabels(axes)
    fig.text(0.07, 0.982, title, fontsize=11, color=INK, weight="bold")
    out = []
    for ln in lines:
        out += textwrap.wrap(ln, 130)
    fig.text(0.07, 0.970, "\n".join(out[:5]), fontsize=7, color=INK, va="top")
    fig.text(0.07, 0.918, "Blue shade: your eye / thesis interval  ·  orange bar + dashed: v0  ·  purple bar + dotted: v1 (hatched = v1 rejected)  ·  "
             "grey bar: R&C CME  ·  IMF: B0 black, Bx blue, By green, Bz red", fontsize=6.3, color=MUTED, va="top")
    fig.subplots_adjust(left=0.12, right=0.97, top=0.905, bottom=0.05)
    pdf.savefig(fig)
    plt.close(fig)
