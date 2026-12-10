"""Tests for the v1 CIR detector on a made-up solar-wind series."""

import numpy as np
import pandas as pd

from swevents import cir_v1


def _synthetic(cir=True, smooth=False, hours=24 * 8, seed=1):
    """Slow wind, then (optionally) a compression, then a fast stream."""
    rng = np.random.default_rng(seed)
    t = pd.date_range("2010-01-01", periods=hours, freq="h", tz="UTC")
    n = len(t)
    on = 24 * 4  # stream interface at day 4
    V = np.where(np.arange(n) < on - 12, 380.0, 650.0) + rng.normal(0, 5, n)
    V[on - 12: on] = np.linspace(380, 650, 12)
    Np = np.full(n, 5.0)
    B = np.full(n, 5.0)
    sig = np.full(n, 1.0)
    beta = np.full(n, 1.5)
    if cir:
        Np[on - 14: on + 4] = 20.0
        B[on - 14: on + 6] = 13.0
        sig[on - 14: on + 6] = 1.0 if smooth else 4.0
        if smooth:
            beta[on - 14: on + 6] = 0.1
    T = np.full(n, 1e5)
    if cir:
        T[on - 14: on + 6] = 5e5
    Ptot = 1.67e-6 * Np * V**2 + B**2 / 805.0 + 1.38e-5 * Np * T / 1e3
    f500 = (V >= 500).astype(float)
    f450 = (V >= 450).astype(float)
    return pd.DataFrame(dict(V_kms=V, Np_cm3=Np, T_K=T, B_nT=B, Ptot_nPa=Ptot, beta=beta,
                             sig_vec=sig, f500=f500, f450=f450), index=t)


def test_stream_episode_found():
    ep = cir_v1.stream_episodes(_synthetic())
    assert len(ep) == 1
    assert ep["onset"].iloc[0] <= pd.Timestamp("2010-01-05", tz="UTC")


def test_compressed_disturbed_region_is_accepted():
    det = cir_v1.detect_cirs_v1(_synthetic())
    assert det["accepted"].sum() == 1
    row = det[det["accepted"]].iloc[0]
    assert row["b_ratio"] > 2 and row["fluct_ratio"] > 2


def test_no_compression_is_rejected():
    det = cir_v1.detect_cirs_v1(_synthetic(cir=False))
    assert det.empty or not det["accepted"].any()


def test_smooth_low_beta_field_is_rejected_as_magnetic_cloud():
    det = cir_v1.detect_cirs_v1(_synthetic(smooth=True))
    assert not det["accepted"].any()
    assert det["reason"].str.contains("IMF not more disturbed|magnetic cloud").any()
