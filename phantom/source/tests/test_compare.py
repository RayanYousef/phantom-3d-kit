import sys, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "source" / "tools"))
import refs, compare

def mask(name): return refs.load_mask(ROOT / "work" / name)
F = mask("front-mask.png")

def test_size(): assert F.shape == (2304, 1728)
def test_shadow_is_not_body(): assert not F[2100, 863]
def test_core_is_body(): assert F[752, 863]
def test_vent_is_body(): assert F[710, 745]
def test_toe_is_body(): assert F[2167, 521]
def test_real_gaps_stay_open():
    for x, y in [(486, 750), (1240, 750), (432, 1210), (1296, 1210)]:
        assert not F[y, x], (x, y)
def test_identical_masks(): assert compare.iou(F, F) == 1.0
def test_shifted_mask_scores_lower(): assert compare.iou(F, np.roll(F, 20, 1)) < 0.93
def test_back_mask_matches_front_outline():
    B = mask("back-mask.png")
    assert compare.iou(F[:1880], B[:1880]) > 0.95

def test_bright_bevel_is_not_a_gap(): assert F[280, 1339]
def test_silver_blade_edge_is_body(): assert F[596, 1410]
def test_backpack_silver_is_body(): assert mask("back-mask.png")[612, 768]
