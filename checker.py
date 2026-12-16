"""Core logic: find missing roll numbers and mark assignments with Gemini."""
import io
import re

from pypdf import PdfReader

# Lines near the top that look like a name or roll number are removed before
# the text is sent to the AI service.
_ID_LINE = re.compile(r"\b(name|roll|reg(istration)?\b|register|student\s*id|usn)\b", re.I)


def roll_from_filename(filename, class_size):
    """Roll number from the digits at the end of the file name, or None.

    Uses the last few digits (as many as class_size has), so both
    'xyz_58.pdf' and 'AV.SC.U4AIE24058.pdf' give 58.
    """
    stem = re.sub(r"\.pdf$", "", filename, flags=re.I).strip()
    m = re.search(r"(\d+)$", stem)
    if not m:
        return None
    roll = int(m.group(1)[-len(str(class_size)):])
    return roll if 1 <= roll <= class_size else None


def find_missing(filenames, class_size):
    """Return (missing rolls, {roll: [files]}, unrecognised files)."""
    by_roll, unrecognised = {}, []
    for name in filenames:
        roll = roll_from_filename(name, class_size)
        if roll is None:
            unrecognised.append(name)
        else:
            by_roll.setdefault(roll, []).append(name)
    missing = [r for r in range(1, class_size + 1) if r not in by_roll]
    return missing, by_roll, unrecognised


def pdf_text(data):
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def strip_identity(text, top_lines=15):
    """Drop name/roll-number lines from the first few lines of a submission."""
    lines = text.splitlines()
    head = [l for l in lines[:top_lines] if not _ID_LINE.search(l)]
    return "\n".join(head + lines[top_lines:])
