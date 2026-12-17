from kukkiri import remaster


def test_staged_blocks_by_card_size():
    assert remaster._staged_blocks_for(8) == 0
    assert remaster._staged_blocks_for(12) == 11
    assert remaster._staged_blocks_for(16) == 25
    assert remaster._staged_blocks_for(20) == 40
    assert remaster._staged_blocks_for(24) == 48


def test_staged_blocks_override(monkeypatch):
    monkeypatch.setenv("KUKKIRI_LTX_RESIDENT_BLOCKS", "7")
    assert remaster._ltx_staged_resident_blocks() == 7
