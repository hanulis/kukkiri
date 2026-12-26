from types import SimpleNamespace

import pytest

from kukkiri import cli
from kukkiri.device import Device


class _Past(Exception):
    pass


def _run(monkeypatch, capsys, gb, full_frame=False):
    monkeypatch.setattr(cli, "pick", lambda: Device.MPS)
    monkeypatch.setattr(cli, "_ram_gb", lambda: gb)

    def past(args):
        raise _Past

    monkeypatch.setattr(cli, "_live_problem", past)
    args = SimpleNamespace(model="kiyo-ltx-v1.2", vr=None, full_frame=full_frame)
    try:
        code = cli._restore(args)
    except _Past:
        code = "past"
    return code, capsys.readouterr().err


@pytest.mark.parametrize("gb", [32, 48, 63.9])
def test_a_mac_under_64_gb_is_refused(monkeypatch, capsys, gb):
    code, err = _run(monkeypatch, capsys, gb)
    assert code == 1 and "needs 64 GB" in err and "kiyo-v4" in err


@pytest.mark.parametrize("gb", [64, 96, None, -1e-6])
def test_a_64_gb_mac_passes_with_the_experimental_note(monkeypatch, capsys, gb):
    code, err = _run(monkeypatch, capsys, gb)
    assert code == "past" and "experimental" in err


def test_full_frame_is_refused_on_a_mac(monkeypatch, capsys):
    code, err = _run(monkeypatch, capsys, 96, full_frame=True)
    assert code == 1 and "--full-frame" in err


def test_a_mac_skips_the_warm_up_clips():
    import torch

    from kukkiri.ltx import LtxRestorer

    ltx = LtxRestorer.__new__(LtxRestorer)
    ran = []
    ltx._warm_clips = lambda n: ran.append(n)
    ltx.device = torch.device("mps")
    ltx.warm(96)
    assert ran == []
    ltx.device, ltx.compiled = torch.device("cpu"), False
    ltx.warm(96)
    assert ran == [96]
