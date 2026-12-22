"""Core logic: find missing roll numbers and mark assignments with Gemini."""
import io
import json
import re
import time

import requests
from pypdf import PdfReader

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

DEFAULT_INSTRUCTIONS = """Marks out of 5:
- 3 marks: every question on the sheet is present and complete
  (for code questions: the code, the pasted output and the errors faced).
- 2 marks: the format follows the topper's assignment (same sections, same order).
Answers may differ from the topper's; do not cut marks for that.
Use steps of 0.5."""

# Lines near the top that look like a name or roll number are removed before
# the text is sent to the AI service.
_ID_LINE = re.compile(r"\b(name|roll|reg(istration)?\b|register|student\s*id|usn)\b", re.I)


def roll_from_filename(filename, class_size):
    """Roll number from the file name, or None.

    Takes the longest run of digits in the name (the registration or roll
    number) and keeps its last few digits (as many as class_size has). So
    'xyz_58.pdf', 'AV.SC.U4AIE24058.pdf', 'AV.SC.U4AIE24058_LAB3.pdf' and
    'AV.SC.U4AIE24058 (1).pdf' all give 58. When two runs are equally long,
    the last one wins.
    """
    stem = re.sub(r"\.pdf$", "", filename, flags=re.I).strip()
    runs = re.findall(r"\d+", stem)
    if not runs:
        return None
    longest = max(len(r) for r in runs)
    digits = [r for r in runs if len(r) == longest][-1]
    roll = int(digits[-len(str(class_size)):])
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


def build_prompt(instructions, questions, topper, submission, total=5):
    return f"""You are checking one student's assignment for an instructor.
Mark it only by the instructor's rules below, exactly and the same way for
every student. The question sheet and the reference (topper's) assignment are
there for the rules to refer to.

INSTRUCTOR'S RULES:
{instructions}

QUESTION SHEET:
{questions}

REFERENCE ASSIGNMENT (topper's, for format):
{topper}

STUDENT'S ASSIGNMENT:
{submission}

Reply with JSON only, in this shape:
{{"marks": <number from 0 to {total}>,
  "missing_or_incomplete": [<question numbers or short names>],
  "reasons": "<why marks were lost, or 'Full marks'>"}}"""


def ask_gemini(prompt, api_key, model, retries=4):
    """Send one prompt to Gemini and return the parsed JSON reply."""
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }
    for attempt in range(retries + 1):
        r = requests.post(GEMINI_URL.format(model=model), json=body,
                          headers={"x-goog-api-key": api_key}, timeout=120)
        if r.status_code in (429, 503) and attempt < retries:
            time.sleep(30 * (attempt + 1))  # free-tier per-minute limit; wait and retry
            continue
        r.raise_for_status()
        text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


def mark_one(text, questions, topper, instructions, ask, total=5):
    """Mark one submission. `ask` takes a prompt and returns the parsed JSON."""
    if not text:
        return {"marks": None, "reasons": "No text found in the PDF (scanned image?). Check by hand."}
    reply = ask(build_prompt(instructions, questions, topper, strip_identity(text), total))
    marks = min(max(float(reply.get("marks", 0)), 0.0), float(total))
    missing = reply.get("missing_or_incomplete") or []
    reasons = reply.get("reasons", "")
    if missing:
        reasons = f"Missing/incomplete: {', '.join(map(str, missing))}. {reasons}"
    return {"marks": marks, "reasons": reasons}


def check_all(submissions, questions, topper, instructions, ask, class_size=62,
              delay=0.0, progress=None, total=5):
    """submissions: {filename: pdf bytes}. Returns (missing, unrecognised, rows)."""
    missing, by_roll, unrecognised = find_missing(submissions, class_size)
    rows = []
    for i, roll in enumerate(sorted(by_roll)):
        files = by_roll[roll]
        if progress:
            progress(i, len(by_roll), roll)
        if len(files) > 1:
            rows.append({"roll": roll, "file": ", ".join(files), "marks": None,
                         "reasons": "More than one file for this roll number. Check by hand."})
            continue
        try:
            result = mark_one(pdf_text(submissions[files[0]]), questions, topper,
                              instructions, ask, total)
        except Exception as e:  # one bad file or API error must not stop the class
            result = {"marks": None, "reasons": f"Could not check: {e}"}
        rows.append({"roll": roll, "file": files[0], **result})
        if delay and i < len(by_roll) - 1:
            time.sleep(delay)
    return missing, unrecognised, rows
