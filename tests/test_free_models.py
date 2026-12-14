import gc
import weakref
from pathlib import Path
from types import SimpleNamespace

import pytest

from kukkiri import cli, split
from kukkiri import remaster as rm
from kukkiri.errors import SourceTruncated


class Model:
    def __init__(self):
        self.me = self


@pytest.fixture
def no_collection():
    gc.disable()
    yield
    gc.enable()


def test_a_split_restore_frees_the_models_of_the_video_before_it(tmp_path, monkeypatch, capsys, no_collection):
    previous = weakref.ref(Model())
    seen = []

    def remaster_split(src, dst, weights, **kw):
        seen.append(previous())
        return SimpleNamespace(fps=25.0, output=dst, frames_touched=1, frames=25, total_s=1.0)

    monkeypatch.setattr(cli, "_RAN", [False])
    monkeypatch.setattr(cli, "_small_gpus", lambda args: False)
    monkeypatch.setattr(cli, "_fit_codec", lambda src, cfg: cfg)
    monkeypatch.setattr(cli, "_subtitle_source", lambda *a, **k: None)
    monkeypatch.setattr(cli, "_split_gpus", lambda *a: [0])
    monkeypatch.setattr(split, "remaster_split", remaster_split)
    args = SimpleNamespace(model="kiyo-v4", max_1080p=False, sensitivity="normal", keep_fps=False, full_frame=False,
                           codec="h264", threshold=None, ffmpeg="ffmpeg", previews=False)
    assert previous() is not None
    assert cli._run_remaster(None, tmp_path / "in.mp4", tmp_path / "o.mp4", tmp_path, args) == 0
    assert seen == [None]


def test_the_retry_of_a_damaged_source_does_not_keep_the_first_attempts_models(tmp_path, monkeypatch, no_collection):
    from kukkiri import video_io, video_io_gpu

    first = []

    def once(src, dst, weights, **kw):
        if not first:
            model = Model()
            first.append(weakref.ref(model))
            raise SourceTruncated(10, 25, 25.0)
        rm._free_previous_models()
        return first[0]()

    monkeypatch.setattr(rm, "_remaster_once", once)
    monkeypatch.setattr(video_io_gpu, "repair_source", lambda src, work, ffmpeg="ffmpeg": Path(src))
    monkeypatch.setattr(video_io, "probe", lambda path: {"nb_frames": 25})
    assert rm.remaster(tmp_path / "in.mp4", tmp_path / "o.mp4", tmp_path, scratch=tmp_path) is None
    assert first[0]() is None
