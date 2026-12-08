from swevents import __version__
from swevents.cli import build_parser, main


def test_version_string():
    assert __version__.count(".") == 2


def test_help_runs():
    assert main([]) == 0


def test_cir_arguments_parse():
    args = build_parser().parse_args(["cir", "data/processed", "--start", "2008-01-01",
                                      "--end", "2019-12-31", "--out", "cirs.csv"])
    assert (args.start, args.end, args.all) == ("2008-01-01", "2019-12-31", False)
