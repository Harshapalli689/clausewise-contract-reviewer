from pathlib import Path
import re
from pypdf import PdfReader
from docx import Document

ALLOWED = {".pdf", ".docx", ".txt", ".md"}

def privacy_flags(text):
    """Return coarse, non-content-bearing flags for review routing."""
    flags = []
    if re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", text): flags.append("email-like data")
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text): flags.append("government-id-like data")
    if re.search(r"\b(?:\d[ -]*?){13,16}\b", text): flags.append("payment-card-like data")
    if re.search(r"\b(?:API|SECRET|ACCESS)[_-]?(?:KEY|TOKEN)\b", text, re.I): flags.append("credential-like data")
    return flags

def extract_text(path):
    ext = Path(path).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, TXT or Markdown.")
    if ext == ".pdf":
        reader = PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if ext == ".docx":
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs).strip()
    return Path(path).read_text(encoding="utf-8", errors="ignore").strip()

def split_clauses(text):
    # Prefer explicit numbered/headed sections; otherwise group paragraphs.
    # Markdown contracts commonly prefix headings with one or more '#'. Strip
    # those markers so headings such as "## 2. Liability" are parsed in the
    # same way as plain-text numbered headings.
    lines = [re.sub(r"^\s*#+\s*", "", x).strip()
             for x in text.replace("\r", "").split("\n") if x.strip()]
    clauses, current_title, current = [], "General / Unclassified", []
    heading = re.compile(r"^((\d+(\.\d+)*[.)]?\s+)|([A-Z][A-Z /&-]{3,}$)|(ARTICLE\s+\w+))")
    for line in lines:
        if heading.match(line) and current:
            clauses.append({"title": current_title, "text": " ".join(current)})
            current, current_title = [], line[:100]
        elif heading.match(line):
            current_title = line[:100]
        current.append(line)
    if current:
        clauses.append({"title": current_title, "text": " ".join(current)})
    if not clauses:
        clauses = [{"title": "Full contract", "text": text}]
    # Merge tiny sections and cap number of chunks for a predictable POC.
    out = []
    for c in clauses:
        if len(c["text"]) < 45 and out:
            out[-1]["text"] += " " + c["text"]
        else:
            out.append(c)
    # A standalone all-caps document title is metadata, not a reviewable clause.
    if len(out) > 1 and len(out[0]["text"]) < 100 and (
        out[0]["text"].isupper() or
        re.search(r"\b(agreement|nda|msa|contract)\b", out[0]["text"], re.I)
    ):
        out = out[1:]
    return out[:35]
