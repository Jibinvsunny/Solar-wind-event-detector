"""Command-line entry point: `swevents`.

    swevents cir <cleaned folder> --start 2008-01-01 --end 2019-12-31 --out cirs.csv

How this file is organised
--------------------------
    Section 1  build_parser(): the commands and their options
    Section 2  main(): run the chosen command
"""

import argparse

from swevents import __version__


# ============================================================================
# SECTION 1: build_parser() - the commands and their options
# ----------------------------------------------------------------------------
# What this section is for:
#   Describes what can be typed after `swevents`, using Python's argparse.
#
# How it works:
#   cir : folder with cleaned 1-min files (output of the R1 pipeline),
#         --start and --end day, --out CSV file, --all to keep rejected
#         candidates too.
# ============================================================================

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="swevents",
        description="Detect solar-wind events (CIRs; sheaths and magnetic clouds to come) in cleaned OMNI data.",
    )
    parser.add_argument("--version", action="version", version=f"swevents {__version__}")
    sub = parser.add_subparsers(dest="command")

    cir = sub.add_parser("cir", help="Detect CIRs in cleaned 1-min data (detector v0).")
    cir.add_argument("folder", help="Folder with omni_1min_clean_* files (output of the R1 pipeline)")
    cir.add_argument("--start", required=True, help="First day, YYYY-MM-DD")
    cir.add_argument("--end", required=True, help="Last day, YYYY-MM-DD")
    cir.add_argument("--out", required=True, help="Output CSV file")
    cir.add_argument("--all", action="store_true", help="Also keep candidates that fail a required criterion")
    return parser


# ============================================================================
# SECTION 2: main() - run the chosen command
# ----------------------------------------------------------------------------
# What this section is for:
#   Reads the command line and calls the matching Python function.
#
# How it works:
#   cir -> swda.load.load_clean() (R1) then swevents.detect_cirs(); only
#          accepted events are saved unless --all is given.
# ============================================================================

def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    if args.command == "cir":
        from swda.load import load_clean

        from swevents import EVENT_COLUMNS, detect_cirs

        events = detect_cirs(load_clean(args.folder, args.start, args.end, columns=EVENT_COLUMNS))
        if not args.all and not events.empty:
            events = events[events["accepted"]]
        events.to_csv(args.out, index=False)
        print(f"{len(events)} CIR(s) written to {args.out}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
