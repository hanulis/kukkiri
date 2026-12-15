from kukkiri import cli


def test_engines_built_for_the_restore_detector_count_as_prepared(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "half_broken", lambda: False)
    (tmp_path / "restore" / "export_b32_fp16").mkdir(parents=True)
    (tmp_path / "restore" / "detector.safetensors").write_bytes(b"")
    (tmp_path / "primary_steps").mkdir()
    (tmp_path / "primary_steps" / "b1.ep").write_bytes(b"")
    assert not cli._gpu_prepared(tmp_path)
    (tmp_path / "restore" / "export_b32_fp16" / "det_b32_h16.engine").write_bytes(b"")
    assert cli._gpu_prepared(tmp_path)
