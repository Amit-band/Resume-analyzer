# app.py
import streamlit as st
import re
from collections import Counter
from io import BytesIO

# optional libs
try:
    import PyPDF2
except Exception:
    PyPDF2 = None

try:
    import docx
except Exception:
    docx = None

# --- text extraction ---
def extract_text(uploaded):
    data = uploaded.read()
    name = uploaded.name.lower()
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    elif name.endswith(".pdf"):
        if not PyPDF2:
            return "ERROR: PyPDF2 not installed in this environment."
        reader = PyPDF2.PdfReader(BytesIO(data))
        pages = [p.extract_text() or "" for p in reader.pages]
        return "\n".join(pages)
    elif name.endswith(".docx"):
        if not docx:
            return "ERROR: python-docx not installed in this environment."
        d = docx.Document(BytesIO(data))
        return "\n".join(p.text for p in d.paragraphs)
    else:
        return ""

# --- simple analysis ---
EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
ACTION_VERBS = ["achieved","led","designed","implemented","built","created","optimized","managed","developed","improved"]

def analyze_text(text, jd_keywords):
    text_lower = text.lower()
    emails = EMAIL_RE.findall(text)
    word_count = len(re.findall(r"\w+", text))
    action_count = sum(text_lower.count(v) for v in ACTION_VERBS)
    jd_matches = [k for k in jd_keywords if k and k.lower() in text_lower]
    # simple score (tunable)
    score = 30
    score += min(30, len(jd_matches) * 8)
    score += min(20, action_count * 3)
    score += 10 if emails else 0
    score += 10 if word_count >= 300 and word_count <= 1200 else (5 if word_count > 200 else 0)
    score = max(0, min(100, score))
    return {
        "emails": list(dict.fromkeys(emails)),
        "word_count": word_count,
        "action_count": action_count,
        "jd_matches": jd_matches,
        "score": score
    }

# --- Streamlit UI ---
st.set_page_config(page_title="Resume Analyzer", page_icon="📄")
st.title("📄 Resume Analyzer — demo")
st.write("Upload a resume (.pdf, .docx, .txt) and optionally enter job keywords (comma separated).")

jd_input = st.text_input("Job keywords (comma separated)", "python,sql,aws,teamwork")
uploaded = st.file_uploader("Upload resume file", type=["pdf","docx","txt"])

if uploaded:
    with st.spinner("Extracting and analyzing..."):
        text = extract_text(uploaded)
        if text.startswith("ERROR:"):
            st.error(text)
        else:
            jd_keywords = [k.strip() for k in jd_input.split(",") if k.strip()]
            result = analyze_text(text, jd_keywords)

            st.subheader("Result")
            st.metric("Score", f"{result['score']}/100")
            st.write("**Word count:**", result["word_count"])
            st.write("**Emails found:**", result["emails"] or "None")
            st.write("**Action verbs count:**", result["action_count"])
            st.write("**Job keyword matches:**", result["jd_matches"] or "None")

            st.subheader("Suggestions")
            suggestions = []
            if not result["emails"]:
                suggestions.append("Add an email address to contact you.")
            if not result["jd_matches"]:
                suggestions.append("Tailor resume to job keywords; add relevant skills/technologies.")
            if result["action_count"] < 2:
                suggestions.append("Use stronger action verbs to describe achievements.")
            if result["word_count"] < 200:
                suggestions.append("Resume looks short — add measurable achievements.")
            if suggestions:
                for s in suggestions:
                    st.write("- " + s)
            else:
                st.write("Looks good — consider minor tailoring for a specific job.")
