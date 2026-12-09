import numpy as np
import pandas as pd

from swevents.compare import match, percentiles, pure_events, scores, slow_wind_ratios


def ev(*pairs):
    return pd.DataFrame({"start_utc": [pd.Timestamp(a, tz="UTC") for a, _ in pairs],
                         "end_utc": [pd.Timestamp(b, tz="UTC") for _, b in pairs]})


def test_pure_events_drop_overlaps_with_icmes():
    hand = ev(("2008-03-01", "2008-03-02"), ("2009-05-01", "2009-05-02"))
    icme = ev(("2009-05-01 12:00", "2009-05-03"))
    pure = pure_events(hand, icme)
    assert len(pure) == 1 and pure.start_utc.iloc[0].year == 2008


def test_match_counts_hits_misses_extras_and_offsets():
    hand = ev(("2008-03-01 00:00", "2008-03-02 00:00"), ("2008-06-01", "2008-06-02"))
    det = ev(("2008-03-01 02:00", "2008-03-02 05:00"), ("2008-09-01", "2008-09-02"))
    h, d = match(hand, det)
    assert h.hit.tolist() == [True, False]
    assert h.start_offset_h.iloc[0] == 2 and h.end_offset_h.iloc[0] == 5
    assert d.matched.tolist() == [True, False]          # the September detection is an extra
    sc = scores(h, d, groups={"2008": (2008,)})
    row = sc.iloc[0]
    assert (row.hits, row.misses, row.extras) == (1, 1, 1)
    assert row.hit_rate == 0.5 and row.precision == 0.5


def test_match_picks_longest_overlap():
    hand = ev(("2008-03-01 00:00", "2008-03-02 00:00"))
    det = ev(("2008-02-28 00:00", "2008-03-01 01:00"), ("2008-03-01 03:00", "2008-03-01 20:00"))
    h, _ = match(hand, det)
    assert h.matched_detection.iloc[0] == 1


def test_slow_wind_ratios_on_a_simple_compression():
    idx = pd.date_range("2008-03-01", periods=96, freq="1h", tz="UTC")
    hrs = np.arange(96)
    h = pd.DataFrame({"V_kms": np.where(hrs < 48, 350.0, 600.0), "Np_cm3": np.where((hrs >= 48) & (hrs < 60), 20.0, 5.0),
                      "T_K": np.where(hrs >= 54, 2e5, 5e4), "B_nT": np.where((hrs >= 48) & (hrs < 60), 15.0, 5.0)}, index=idx)
    h["Pdyn_nPa"] = 1.6726e-6 * h.Np_cm3 * h.V_kms ** 2
    h["Ptot_nPa"] = h.B_nT ** 2 / 2513.0 + h.Np_cm3 * 1.380649e-23 * h.T_K * 1e15
    r = slow_wind_ratios(ev(("2008-03-03 00:00", "2008-03-03 11:00")), h)
    assert r.Np_cm3_ratio.iloc[0] == 4.0 and r.B_nT_ratio.iloc[0] == 3.0
    assert r.dV_kms.iloc[0] == 250.0 and r.duration_h.iloc[0] == 11.0
    pc = percentiles(r)
    assert {"p05", "p10", "p25", "p50", "n"} <= set(pc.columns)
