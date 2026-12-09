# Changelog

## Unreleased

- Validation against the hand-made thesis catalogue, 2008–2019 (`swevents.compare`, `scripts/validate_cir_cycle24.py`): pure thesis CIRs (no overlap with a Richardson & Cane CME disturbance), hits / misses / extra detections with start and end offsets, scores for even years (set A) and odd years (set B), reasons for misses, and slow-wind ratios of the thesis CIRs for step-2 thresholds. 4 new tests.
- `examples/quicklook_pdf.py`: one quick-look page per detected event, for checking detections by eye.
- `examples/event_pages.py` + `scripts/make_event_pages.py`: thesis-style pages (layout of Sunny 2022, Fig. 3.1: V, N, P, T, beta, IMF, AE, SYM-H against day of year) for every validation case — misses, extras, hits and mixed CIR+CME events — with an event code (TYPE-yyyy-ddd) and an event list for marking by eye.
- Result for detector v0: 202 of 249 pure thesis CIRs found (81 %; set A 82 %, set B 80 %); 75 % of detections match a thesis CIR; median start and end offsets +1.3 h and +1.4 h.

## v0.1.0 — 8 December 2026

- CIR detector v0 (`swevents.cir`, `swevents cir` command): thesis criteria plus stream-interface signatures, one pass/fail column per criterion. Moved here from the Solar-wind-data-analyzer repository (where it was `swda.events`), so that the data pipeline (R1) and the event detection (R6) are separate projects.
