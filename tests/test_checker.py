"""Run with:  python -m pytest tests  (no API key needed; the AI is faked)."""
import io
import os
import sys

from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from checker import build_prompt, check_all, find_missing, mark_one, roll_from_filename  # noqa: E402


def make_pdf(lines):
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for i, line in enumerate(lines):
        c.drawString(50, 800 - 15 * i, line)
    c.showPage()
    c.save()
    return buf.getvalue()


FULL = ["Name: Ravi Kumar", "Roll No: 27", "Q1 Code", "Q1 Output", "Q1 Errors faced",
        "Q2 Code", "Q2 Output", "Q2 Errors faced", "Q3 Code", "Q3 Output", "Q3 Errors faced"]
PARTIAL = FULL[:8]  # no Q3


def fake_ask(prompt):
    """Stands in for Gemini: 1 mark per question present, plus 2 for format."""
    student = prompt.split("STUDENT'S ASSIGNMENT:")[1]
    assert "Ravi Kumar" not in student and "Roll No" not in student  # identity stripped
    missing = [q for q in ("Q1", "Q2", "Q3") if q not in student]
    return {"marks": 5 - len(missing), "missing_or_incomplete": missing,
            "reasons": "Full marks" if not missing else "Question missing."}


def test_roll_from_filename():
    assert roll_from_filename("cse_58.pdf", 62) == 58
    assert roll_from_filename("AV.SC.U4AIE24005.pdf", 62) == 5
    assert roll_from_filename("A_7.PDF", 62) == 7
    assert roll_from_filename("notes.pdf", 62) is None
    assert roll_from_filename("x_99.pdf", 62) is None


def test_roll_from_filename_with_extra_text():
    # Real submissions often add a lab number, a copy number or a note
    # after the registration number.
    assert roll_from_filename("AV.SC.U4AIE24005_LAB3.pdf", 62) == 5
    assert roll_from_filename("AV.SC.U4AIE24017-LAB-3.pdf", 62) == 17
    assert roll_from_filename("AV.SC.U4AIE24026_3.pdf", 62) == 26
    assert roll_from_filename("AV.SC.U4AIE24020 (2).pdf", 62) == 20
    assert roll_from_filename("AV.SC.U4AIE24021-fs3 (1).pdf", 62) == 21
    assert roll_from_filename("AV.SC.U4AIE24027_FS.pdf", 62) == 27
    assert roll_from_filename("AV.SC.U4AIE24034(Week 3).pdf", 62) == 34
    assert roll_from_filename("AV.SC.U4AIE24054....pdf", 62) == 54
    assert roll_from_filename("CSE_A_01.pdf", 62) == 1


def test_find_missing_with_extra_text():
    names = ["AV.SC.U4AIE24003.pdf", "AV.SC.U4AIE24005_LAB3.pdf",
             "AV.SC.U4AIE24009_lab3.pdf", "AV.SC.U4AIE24039 (1).pdf"]
    missing, by_roll, unrec = find_missing(names, 62)
    assert sorted(by_roll) == [3, 5, 9, 39]
    assert all(len(files) == 1 for files in by_roll.values())
    assert unrec == [] and 5 not in missing and 39 not in missing


def test_find_missing():
    missing, by_roll, unrec = find_missing(["a_1.pdf", "b_3.pdf", "c.pdf"], 4)
    assert missing == [2, 4] and sorted(by_roll) == [1, 3] and unrec == ["c.pdf"]


def test_check_all_end_to_end():
    subs = {
        "CSE_A_01.pdf": make_pdf(FULL),
        "AV.SC.U4AIE24027.pdf": make_pdf(FULL),
        "student_58.pdf": make_pdf(PARTIAL),
        "scan_12.pdf": make_pdf([]),          # no text, like a scanned image
        "x_33.pdf": make_pdf(FULL), "y_33.pdf": make_pdf(FULL),  # duplicate roll
        "notes.pdf": make_pdf(FULL),          # no roll number
    }
    missing, unrec, rows = check_all(subs, "Q1 Q2 Q3", "topper text", "rules", fake_ask)
    by_roll = {r["roll"]: r for r in rows}

    assert len(missing) == 62 - 5 and 2 in missing and 58 not in missing
    assert unrec == ["notes.pdf"]
    assert by_roll[1]["marks"] == 5 and by_roll[27]["marks"] == 5
    assert by_roll[58]["marks"] == 4 and "Q3" in by_roll[58]["reasons"]
    assert by_roll[12]["marks"] is None and "Check by hand" in by_roll[12]["reasons"]
    assert by_roll[33]["marks"] is None and "More than one file" in by_roll[33]["reasons"]


def test_instructor_rules_decide_marking():
    prompt = build_prompt("Check that answers are correct. Out of 10.", "Q1", "topper", "answer", 10)
    assert "Check two things only" not in prompt
    assert "Check that answers are correct" in prompt and "from 0 to 10" in prompt
    result = mark_one("Q1 answer", "Q1", "topper", "rules", lambda p: {"marks": 8, "reasons": "ok"}, 10)
    assert result["marks"] == 8  # not cut down to 5
