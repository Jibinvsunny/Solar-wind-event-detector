"""Solar-wind event detection (R6): find CIRs, sheaths and magnetic clouds in
cleaned OMNI data.

The cleaned data come from the R1 pipeline, the ``swda`` package
(https://github.com/Jibinvsunny/Solar-wind-data-analyzer); this package only
detects events in them.

    swevents.cir      corotating interaction regions (CIRs), detector v0
    swevents.cli      the `swevents` command

Sheath and magnetic-cloud detectors will follow in the same style: every
threshold lives in a settings dataclass, and every event keeps a pass/fail
column for each criterion, so a detected list can be compared criterion by
criterion with a hand-made catalogue.
"""

from swevents.cir import CIRSettings, detect_cirs, hourly

__version__ = "0.1.0"

# Columns the detectors read from the cleaned files (others are skipped to save memory)
EVENT_COLUMNS = ["time_utc", "V_kms", "Np_cm3", "T_K", "B_nT", "Bx_nT", "By_gsm_nT",
                 "Bz_gsm_nT", "Pdyn_nPa", "Ptot_nPa", "beta_p", "SYMH_nT"]

__all__ = ["CIRSettings", "detect_cirs", "hourly", "EVENT_COLUMNS"]
