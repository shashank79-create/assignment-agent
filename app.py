"""Streamlit page for the instructor. Run with:  streamlit run app.py"""
import csv
import io
import os

import streamlit as st

from checker import DEFAULT_INSTRUCTIONS, ask_gemini, check_all, find_missing, pdf_text

st.set_page_config(page_title="Assignment Checker", layout="wide")
st.title("Assignment Checker")

with st.sidebar:
    api_key = st.text_input("Gemini API key", value=os.environ.get("GEMINI_API_KEY", ""),
                            type="password")
    model = st.text_input("Model", value="gemini-3.5-flash-lite")
    class_size = st.number_input("Class size", min_value=1, value=62)
    total = st.number_input("Total marks", min_value=1, value=5)
    delay = st.number_input("Seconds between students", min_value=0.0, value=6.0,
                            help="Keeps under the free tier's requests-per-minute limit.")

files = st.file_uploader("Student assignments (PDF, file name ends with roll number)",
                         type="pdf", accept_multiple_files=True)
col1, col2 = st.columns(2)
sheet = col1.file_uploader("Question sheet (PDF)", type="pdf")
topper = col2.file_uploader("Topper's assignment (PDF)", type="pdf")
instructions = st.text_area("Your instructions for marking", value=DEFAULT_INSTRUCTIONS,
                            height=180)

if files:
    missing, _, unrecognised = find_missing([f.name for f in files], class_size)
    st.subheader(f"Not submitted ({len(missing)})")
    st.write(", ".join(map(str, missing)) or "Everyone submitted.")
    if unrecognised:
        st.warning("No roll number found in: " + ", ".join(unrecognised))

if st.button("Check and mark", type="primary",
             disabled=not (files and sheet and topper and api_key)):
    bar = st.progress(0.0)
    missing, unrecognised, rows = check_all(
        {f.name: f.getvalue() for f in files},
        pdf_text(sheet.getvalue()), pdf_text(topper.getvalue()), instructions,
        ask=lambda p: ask_gemini(p, api_key, model),
        class_size=class_size, delay=delay, total=total,
        progress=lambda i, n, roll: bar.progress(i / n, text=f"Checking roll {roll}"))
    bar.progress(1.0, text="Done")
    st.session_state["rows"] = rows

if "rows" in st.session_state:
    rows = st.session_state["rows"]
    st.subheader(f"Marks out of {total} (DRAFT: review before making them final)")
    st.dataframe(rows, use_container_width=True, hide_index=True)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["roll", "file", "marks", "reasons"])
    writer.writeheader()
    writer.writerows(rows)
    st.download_button("Download CSV", buf.getvalue(), "marks_draft.csv", "text/csv")
