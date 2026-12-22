# Assignment Checker

Finds which roll numbers have not submitted and gives each submitted PDF a
**draft** mark (out of 5 by default), using only the instructor's own marking
rules, with the question sheet and the topper's assignment for reference.

## Setup (Windows, once)

1. Install Python 3.10 or newer from python.org (tick "Add Python to PATH").
2. Open Command Prompt in this folder and run:
   ```
   pip install -r requirements.txt
   ```
3. Get a free Gemini API key: sign in at https://aistudio.google.com with a
   Google account, click **Get API key**, then **Create API key**. No card is needed.

## Run

```
streamlit run app.py
```

A page opens in the browser. Paste the API key in the left panel, then:

1. Drop in all the student PDFs (file names must contain the roll number,
   e.g. `CSE_58.pdf`, `AV.SC.U4AIE24058.pdf` or `AV.SC.U4AIE24058_LAB3 (1).pdf`).
2. Add the question sheet PDF and the topper's PDF.
3. Write the marking rules in the instructions box. They decide everything:
   what is checked and how the marks split. Set the total in the left panel.
4. Click **Check and mark**, then **Download CSV**.

The "Not submitted" list shows as soon as the PDFs are added; it needs no AI.

## How it works

- **Missing list:** the longest run of digits in each file name is taken as
  the roll or registration number, and its last digits are the roll number
  (the last 2 digits for a class of 62). Extra text after it, like `_LAB3`,
  `_FS` or a copy number such as ` (1)`, is ignored. Rolls 1 to 62 without a file are missing.
  Files with no usable number are listed separately.
- **Marking:** the text of each PDF is sent to Gemini with the question sheet,
  the topper's text and the instructions, with the same prompt for every student
  and temperature 0. Gemini returns marks, missing questions and reasons.
- Flagged for checking by hand, never guessed: a PDF with no text (scanned),
  two files for one roll number, or an API error.

## Free tier limits

The free tier allows a limited number of requests per minute and per day,
which differ by model. See them at https://aistudio.google.com/rate-limit.
The app waits 6 seconds between students and retries when the limit is hit,
so 62 students take about 7 minutes. If the model name stops working, pick
another Flash or Flash-Lite model from that page and type it in the left panel.

## Privacy (please read)

- The file name and roll number are **not** sent to the AI. Lines near the top
  of each PDF that mention a name, roll or registration number are removed first.
  Names written elsewhere in the text are not removed.
- Google's terms for the **free** Gemini tier say that what is sent may be used
  to improve Google's products and may be read by human reviewers, and ask users
  not to send personal information. Get the college's approval before using it
  on real student work, or use a paid key, where that does not apply.

## Marks are a draft

Review the table before entering marks anywhere. The AI can misjudge, and
the instructor is the final say.

## Tests

```
pip install pytest reportlab
python -m pytest tests
```
The tests use made-up PDFs and a fake AI, so they need no key.
