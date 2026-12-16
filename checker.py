"""Core logic: find missing roll numbers and mark assignments with Gemini."""
import re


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
