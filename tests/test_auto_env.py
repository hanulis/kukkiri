import os

from kukkiri import remaster


def test_each_video_starts_from_the_users_settings(monkeypatch):
    monkeypatch.setattr(remaster, "_USER_ENV", None)
    monkeypatch.delenv("KUKKIRI_PRIMARY_BATCH", raising=False)
    monkeypatch.setenv("KUKKIRI_FRAME_BUDGET_GB", "3")
    remaster._reset_auto_env()
    os.environ["KUKKIRI_PRIMARY_BATCH"] = "8"
    os.environ["KUKKIRI_FRAME_BUDGET_GB"] = "1.5"
    remaster._reset_auto_env()
    assert "KUKKIRI_PRIMARY_BATCH" not in os.environ
    assert os.environ["KUKKIRI_FRAME_BUDGET_GB"] == "3"


def test_a_split_worker_keeps_its_settings(monkeypatch):
    monkeypatch.setattr(remaster, "_USER_ENV", {"KUKKIRI_PRIMARY_BATCH": None, "KUKKIRI_FRAME_BUDGET_GB": None})
    monkeypatch.setenv("KUKKIRI_KEEP_MODELS", "1")
    monkeypatch.setenv("KUKKIRI_PRIMARY_BATCH", "1")
    monkeypatch.setenv("KUKKIRI_FRAME_BUDGET_GB", "1")
    remaster._reset_auto_env()
    assert os.environ["KUKKIRI_PRIMARY_BATCH"] == "1" and os.environ["KUKKIRI_FRAME_BUDGET_GB"] == "1"
