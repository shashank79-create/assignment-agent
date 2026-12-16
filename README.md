# Assignment Checker

Finds which roll numbers have not submitted and gives each submitted PDF a
**draft** mark out of 5, based on the question sheet, the topper's assignment
(for format) and the instructor's own marking rules.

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

1. Drop in all the student PDFs (file names must end with the roll number,
   e.g. `CSE_58.pdf` or `AV.SC.U4AIE24058.pdf`).
2. Add the question sheet PDF and the topper's PDF.
3. Edit the marking instructions if needed (the mark split lives here).
4. Click **Check and mark**, then **Download CSV**.

The "Not submitted" list shows as soon as the PDFs are added; it needs no AI.

