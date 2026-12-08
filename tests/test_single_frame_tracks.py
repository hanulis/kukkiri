import numpy as np

from kukkiri.detector import Detection
from kukkiri.tracker import GappedTracker

H, W = 540, 960
SMALL, BIG = (572, 413, 654, 538), (518, 180, 654, 539)


def _det(box, score):
    m = np.zeros((H, W), bool)
    x0, y0, x1, y1 = box
    m[y0:y1, x0:x1] = True
    return Detection(box, score, 0, m)


def _run(score):
    tr, tracks = GappedTracker(), []
    for fi in range(100, 130):
        tracks += tr.push(fi, [_det(SMALL if fi == 100 else BIG, score if fi == 100 else 0.9)])
    return tracks + tr.finish()


def test_a_confident_one_frame_track_is_kept():
    assert sorted((t.start, t.end) for t in _run(0.86)) == [(100, 100), (101, 129)]


def test_a_weak_one_frame_track_is_still_dropped():
    assert sorted((t.start, t.end) for t in _run(0.3)) == [(101, 129)]
