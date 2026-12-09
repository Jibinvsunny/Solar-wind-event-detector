"""One quick-look page per event, for checking detections by eye.

    python examples/quicklook_pdf.py <hourly pickle or cleaned folder> <events csv> <out.pdf> [--thesis thesis.csv] [--icmes rc.csv]

Each page: V, Np, T, |B| with Bz, Pdyn, SYM-H over the event +- 2 days.
Blue shading = the detected event, orange bar = thesis CIRs, grey bar = R&C CME disturbances
(shock to ICME end). The page title carries the event number used in the marking sheet.
"""

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

BLUE, ORANGE, GREY, INK, MUTED = "#257de0", "#f47230", "#9c9c9c", "#191919", "#666666"
PANELS = [("V_kms", "V (km/s)", False), ("Np_cm3", "Np (cm$^{-3}$)", False), ("T_K", "T (K)", True),
          ("B_nT", "|B|, Bz (nT)", False), ("Pdyn_nPa", "Pdyn (nPa)", False), ("SYMH_nT", "SYM-H (nT)", False)]


def _bars(ax, intervals, color, t0, t1):
    for s, e in intervals:
        if e > t0 and s < t1:
            ax.axvspan(max(s, t0), min(e, t1), ymin=0, ymax=0.06, color=color, lw=0)


def make_pdf(h: pd.DataFrame, events: pd.DataFrame, out: str, thesis=None, icmes=None, pad="2D"):
    pad = pd.Timedelta(pad)
    th = list(zip(thesis.start_utc, thesis.end_utc)) if thesis is not None else []
    ic = list(zip(icmes.start_utc, icmes.end_utc)) if icmes is not None else []
    with PdfPages(out) as pdf:
        for i, e in events.reset_index(drop=True).iterrows():
            t0, t1 = e.start_utc - pad, e.end_utc + pad
            w = h.loc[t0:t1]
            fig, axes = plt.subplots(len(PANELS), 1, figsize=(8.27, 11.0), sharex=True)
            for ax, (c, lab, log) in zip(axes, PANELS):
                if c in w:
                    ax.plot(w.index, w[c], color=INK, lw=1.0)
                if c == "B_nT" and "Bz_gsm_nT" in w:
                    ax.plot(w.index, w["Bz_gsm_nT"], color=BLUE, lw=0.8)
                    ax.axhline(0, color=MUTED, lw=0.5)
                if log:
                    ax.set_yscale("log")
                ax.axvspan(e.start_utc, e.end_utc, color=BLUE, alpha=0.15, lw=0)
                _bars(ax, th, ORANGE, t0, t1)
                _bars(ax, ic, GREY, t0, t1)
                ax.set_ylabel(lab, fontsize=8, color=INK)
                ax.tick_params(labelsize=7, colors=MUTED)
                ax.grid(color="#e6e6e6", lw=0.5)
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
            axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%H:%M"))
            title = (f"Event {i + 1}: {e.start_utc:%Y-%m-%d %H:%M} to {e.end_utc:%Y-%m-%d %H:%M} UT"
                     f"  ({(e.end_utc - e.start_utc) / pd.Timedelta('1h'):.0f} h)")
            fig.suptitle(title, fontsize=10, color=INK, x=0.05, ha="left")
            fig.text(0.05, 0.955, "Blue shade: detected event · orange bar: thesis CIR · grey bar: R&C CME (shock to ICME end)"
                     " · |B| black, Bz blue", fontsize=7, color=MUTED)
            fig.tight_layout(rect=(0, 0, 1, 0.95))
            pdf.savefig(fig)
            plt.close(fig)


if __name__ == "__main__":
    from swevents.compare import read_events, read_rc_icmes
    ap = argparse.ArgumentParser()
    ap.add_argument("hourly"); ap.add_argument("events"); ap.add_argument("out")
    ap.add_argument("--thesis"); ap.add_argument("--icmes")
    a = ap.parse_args()
    h = pd.read_pickle(a.hourly)
    make_pdf(h, read_events(a.events), a.out,
             read_events(a.thesis) if a.thesis else None, read_rc_icmes(a.icmes) if a.icmes else None)
