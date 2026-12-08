from kukkiri import device


def _fresh(monkeypatch, cuda=True, libs_load=True):
    monkeypatch.setattr(device, "_nv_video", None)
    monkeypatch.setattr(device, "pick", lambda: device.Device.CUDA if cuda else device.Device.MPS)
    monkeypatch.setattr(device, "_nv_video_libs", lambda: libs_load)


def test_nv_video_when_the_libraries_load(monkeypatch):
    _fresh(monkeypatch)
    assert device.nv_video()


def test_no_nv_video_without_the_libraries(monkeypatch):
    _fresh(monkeypatch, libs_load=False)
    assert not device.nv_video()


def test_no_nv_video_off_nvidia(monkeypatch):
    _fresh(monkeypatch, cuda=False)
    assert not device.nv_video()


def test_no_split_without_nv_video(monkeypatch, tmp_path):
    from types import SimpleNamespace

    from kukkiri import cli

    _fresh(monkeypatch, libs_load=False)
    args = SimpleNamespace(gpus=None, gpu=None, restart=False)
    assert cli._split_gpus(args, tmp_path / "in.mp4", tmp_path / "out.mp4", SimpleNamespace(ltx=False)) is None


def test_explicit_split_stops_without_nv_video(monkeypatch, tmp_path):
    import pytest

    from kukkiri import split
    from kukkiri.errors import Explained

    _fresh(monkeypatch, libs_load=False)
    with pytest.raises(Explained, match="--gpus"):
        split._split_once(tmp_path / "in.mp4", tmp_path / "out.mp4", tmp_path, None, [0, 1], 10.0, None, "ffmpeg",
                          None, None, None, None)
