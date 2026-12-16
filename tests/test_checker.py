"""Run with:  python -m pytest tests"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from checker import roll_from_filename  # noqa: E402


def test_roll_from_filename():
    assert roll_from_filename("cse_58.pdf", 62) == 58
    assert roll_from_filename("AV.SC.U4AIE24005.pdf", 62) == 5
    assert roll_from_filename("A_7.PDF", 62) == 7
    assert roll_from_filename("notes.pdf", 62) is None
    assert roll_from_filename("x_99.pdf", 62) is None
