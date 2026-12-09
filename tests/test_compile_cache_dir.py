from pathlib import Path

from kukkiri import remaster


def test_next_to_the_weights(monkeypatch):
    monkeypatch.setattr(remaster.sys, "platform", "win32")
    assert remaster._compile_cache_dir(Path("D:/kukkiri/models/ltx-v1")) == Path("D:/kukkiri/models/ltx-v1/inductor")


def test_windows_non_english_path_goes_to_programdata(monkeypatch):
    monkeypatch.setattr(remaster.sys, "platform", "win32")
    monkeypatch.setenv("PROGRAMDATA", "C:/ProgramData")
    got = remaster._compile_cache_dir(Path("D:/\u6d4b\u8bd5/kukkiri/models/ltx-v1"))
    assert got == Path("C:/ProgramData/kukkiri/inductor")


def test_other_systems_keep_it_next_to_the_weights(monkeypatch):
    monkeypatch.setattr(remaster.sys, "platform", "linux")
    w = Path("/home/\u6d4b\u8bd5/models/ltx-v1")
    assert remaster._compile_cache_dir(w) == w / "inductor"
