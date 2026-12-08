import argparse

import pytest

from kukkiri import cli


def test_percent_accepts_0_to_100():
    assert cli._percent("4") == 4.0 and cli._percent("0") == 0.0 and cli._percent("100") == 100.0
    for bad in ("-1", "101", "nan", "x"):
        with pytest.raises(argparse.ArgumentTypeError):
            cli._percent(bad)


def test_the_default_matches_the_restore_config():
    from kukkiri.remaster import RemasterConfig

    assert cli.LTX_MIN_SIZE_PCT / 100 == RemasterConfig().ltx_min_size
