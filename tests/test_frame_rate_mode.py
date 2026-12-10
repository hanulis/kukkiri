from kukkiri import video_io
from kukkiri.video_io import frame_rate_mode


def test_ffmpeg_5_and_newer_get_fps_mode(monkeypatch):
    monkeypatch.setattr(video_io, "_ffmpeg_version", lambda _f: (9, 1))
    assert frame_rate_mode("ffmpeg", "cfr") == ["-fps_mode", "cfr"]
    assert frame_rate_mode("ffmpeg", "passthrough") == ["-fps_mode", "passthrough"]


def test_ffmpeg_4_keeps_vsync(monkeypatch):
    monkeypatch.setattr(video_io, "_ffmpeg_version", lambda _f: (4, 4))
    assert frame_rate_mode("ffmpeg", "cfr") == ["-vsync", "cfr"]
    assert frame_rate_mode("ffmpeg", "passthrough") == ["-vsync", "0"]


def test_an_unknown_version_is_asked(monkeypatch):
    monkeypatch.setattr(video_io, "_ffmpeg_version", lambda _f: (0, 0))
    monkeypatch.setattr(video_io, "_has_fps_mode", lambda _f: True)
    assert frame_rate_mode("ffmpeg", "cfr") == ["-fps_mode", "cfr"]
    monkeypatch.setattr(video_io, "_has_fps_mode", lambda _f: False)
    assert frame_rate_mode("ffmpeg", "cfr") == ["-vsync", "cfr"]


def test_the_probe_on_real_ffmpeg():
    import shutil

    import os

    for f in {"/usr/bin/ffmpeg", shutil.which("ffmpeg")}:
        if f and os.path.exists(f) and video_io._ffmpeg_version(f) != (0, 0):
            video_io._has_fps_mode.cache_clear()
            assert video_io._has_fps_mode(f) == (video_io._ffmpeg_version(f) >= (5, 1))


def test_the_version_line_is_read(monkeypatch):
    video_io._ffmpeg_version.cache_clear()

    class R:
        stdout = "ffmpeg version 4.4.2-0ubuntu0.22.04.1 Copyright (c) 2000-2021 the FFmpeg developers\n"

    monkeypatch.setattr(video_io.subprocess, "run", lambda *a, **k: R())
    assert video_io._ffmpeg_version("ffmpeg-x") == (4, 4)
    video_io._ffmpeg_version.cache_clear()


def test_ffmpeg_5_0_has_no_fps_mode_yet(monkeypatch):
    monkeypatch.setattr(video_io, "_ffmpeg_version", lambda _f: (5, 0))
    assert frame_rate_mode("ffmpeg", "cfr") == ["-vsync", "cfr"]
    monkeypatch.setattr(video_io, "_ffmpeg_version", lambda _f: (5, 1))
    assert frame_rate_mode("ffmpeg", "cfr") == ["-fps_mode", "cfr"]
