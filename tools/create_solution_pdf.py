"""Build the jury-facing ClauseWise solution PDF from the verified project facts."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "CLAUSEWISE_COMPLETE_SOLUTION_SUBMISSION.pdf"


def p(text, style):
    return Paragraph(text, style)


def build():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=colors.HexColor("#17345A"), alignment=TA_CENTER, spaceAfter=12))
    styles.add(ParagraphStyle(name="CoverSub", parent=styles["Normal"], fontName="Helvetica", fontSize=12, leading=18, textColor=colors.HexColor("#53677F"), alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=22, textColor=colors.HexColor("#17345A"), spaceBefore=8, spaceAfter=8))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=colors.HexColor("#2875BE"), spaceBefore=7, spaceAfter=5))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=14, textColor=colors.HexColor("#40516A"), spaceAfter=6))
    styles.add(ParagraphStyle(name="Smallx", parent=styles["BodyText"], fontName="Helvetica", fontSize=8, leading=11, textColor=colors.HexColor("#66758A"), spaceAfter=4))
    styles.add(ParagraphStyle(name="Bulletx", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13, leftIndent=12, firstLineIndent=-8, textColor=colors.HexColor("#40516A"), spaceAfter=3))
    styles.add(ParagraphStyle(name="CodeX", parent=styles["BodyText"], fontName="Courier", fontSize=8, leading=11, textColor=colors.HexColor("#2F4B68"), backColor=colors.HexColor("#F3F7FB"), borderPadding=6, spaceAfter=7))

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm, title="ClauseWise Complete Solution Submission", author="ClauseWise")
    story = []
    story += [Spacer(1, 38*mm), p("ClauseWise", styles["CoverTitle"]), p("Playbook-First Vendor Contract Review", styles["CoverSub"]), Spacer(1, 8*mm), p("Problem Statement 3B - Vendor Contract Redline & Playbook Reviewer", styles["CoverSub"]), Spacer(1, 16*mm), p("Complete solution guide for jury review", styles["CoverSub"]), PageBreak()]

    story += [p("1. Executive summary", styles["H1x"]), p("ClauseWise helps Legal and Procurement teams review vendor NDAs and MSAs against an internal negotiation playbook. It extracts clauses, retrieves policy evidence, scores commercial risk, explains exposure in plain English, and proposes redline wording for qualified legal approval.", styles["Bodyx"]), p("The application is a React/Vite frontend with a Flask backend, SQLite persistence, an OpenAI-compatible Claude API adapter, deterministic mock mode, and a RAG pipeline with optional ChromaDB semantic retrieval plus a TF-IDF fallback.", styles["Bodyx"])]
    story += [p("2. End-to-end architecture", styles["H1x"]), p("React/Vite upload -> Flask validation and extraction -> SQLite persistence -> clause parser -> playbook chunking -> semantic retrieval or TF-IDF fallback -> Claude API or mock analysis -> normalized risk, evidence and redline result -> scorecard, Copilot, approvals, reports and history.", styles["Bodyx"])]
    architecture = [[p("Layer", styles["Smallx"]), p("Implementation", styles["Smallx"])], [p("Frontend", styles["Smallx"]), p("React 18, Vite, Lucide and Recharts. Login, signup, role-aware navigation, review scorecard, Copilot, support and reports.", styles["Smallx"])], [p("Backend", styles["Smallx"]), p("Flask, Flask-CORS, document extraction, API validation and role/session checks.", styles["Smallx"])], [p("Storage", styles["Smallx"]), p("SQLite tables for users, playbooks, contracts, review results and playbook versions.", styles["Smallx"])], [p("RAG", styles["Smallx"]), p("Stable PB-### chunk IDs, optional persistent ChromaDB plus sentence-transformer embeddings, and deterministic TF-IDF fallback.", styles["Smallx"])], [p("Model", styles["Smallx"]), p("Anthropic Claude (Messages API), with MOCK_MODE for reproducible offline demonstrations.", styles["Smallx"])]]
    t = Table(architecture, colWidths=[32*mm, 138*mm]); t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#EAF3FF")), ("GRID", (0,0), (-1,-1), .3, colors.HexColor("#D8E3EF")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 6), ("RIGHTPADDING", (0,0), (-1,-1), 6)])); story += [t]

    story += [p("3. Main user journey", styles["H1x"]), p("1. Open the login page and sign up or sign in. 2. Select Legal Admin for the local demo. 3. Upload the internal playbook. 4. Upload a sample NDA or MSA. 5. Analyze the agreement. 6. Review risk, evidence, explanation and suggested redline. 7. Ask Review Copilot questions. 8. Approve or request changes to redlines. 9. Download the readable report or reopen it from Recent Reviews.", styles["Bodyx"]), p("4. Signup and access", styles["H1x"]), p("Normal local signup is available from the login screen. The signup form validates email and requires a password with at least 12 characters, uppercase, lowercase, number and special character. Accounts are stored with salted PBKDF2 hashes. The local demo supports all three roles. Strict AUTH_REQUIRED=true mode uses configured administrator records and protects role-sensitive backend actions.", styles["Bodyx"])]
    creds = [[p("Role", styles["Smallx"]), p("Local demo email", styles["Smallx"]), p("Local demo password", styles["Smallx"])], [p("Legal Admin", styles["Smallx"]), p("admin.demo@clausewise.local", styles["Smallx"]), p("ClauseWiseAdmin!2026", styles["Smallx"])], [p("Legal Reviewer", styles["Smallx"]), p("reviewer.demo@clausewise.local", styles["Smallx"]), p("ClauseWiseReview!2026", styles["Smallx"])], [p("Procurement Viewer", styles["Smallx"]), p("procurement.demo@clausewise.local", styles["Smallx"]), p("ClauseWiseProcure!2026", styles["Smallx"])]]
    t = Table(creds, colWidths=[38*mm, 65*mm, 65*mm]); t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#FFF3DF")), ("GRID", (0,0), (-1,-1), .3, colors.HexColor("#E4D5B8")), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5)])); story += [t, p("These are synthetic local POC values only and must not be reused outside the demo.", styles["Smallx"])]

    story += [p("5. Risk and redline output", styles["H1x"]), p("Each clause receives Low, Medium or High risk, a plain-English commercial explanation, the original wording, retrieved playbook evidence, a suggested redline, a negotiation action and an approval status. The report also displays clause coverage percentage, retriever mode and risk counts.", styles["Bodyx"]), p("6. Review Copilot", styles["H1x"]), p("Review Copilot is available from the lower-right button while reviewing a contract. It is grounded with active playbook excerpts and the saved review result. Recommended prompts include:", styles["Bodyx"])]
    for item in ["What should I fix first?", "Explain the High-risk clauses.", "Which playbook rules support the redlines?"]:
        story.append(p("- " + item, styles["Bulletx"]))
    story += [p("The backend limits messages to 4,000 characters, rejects empty questions, and uses prompt instructions that treat uploaded text as untrusted data. Copilot is advisory and must not replace qualified legal review.", styles["Bodyx"])]
    story += [p("7. Contact Support", styles["H1x"]), p("The support page tells users to use Review Copilot first, verify the answer against clause evidence and playbook basis, then escalate with only the review ID, Copilot question, expected behavior and observed behavior. Contract text, passwords and API keys should never be copied into a support request.", styles["Bodyx"])]
    story += [p("8. Run instructions", styles["H1x"]), p("Backend", styles["H2x"]), p("cd vendor-contract-reviewer<br/>source backend/.venv/bin/activate<br/>python backend/run.py", styles["CodeX"]), p("Frontend", styles["H2x"]), p("cd /home/labuser/Downloads/vendor-contract-reviewer/frontend<br/>conda activate clausewise-node<br/>npm run dev", styles["CodeX"]), p("Open http://localhost:5173. The backend runs on http://localhost:5000.", styles["Bodyx"])]
    story += [p("9. Validation evidence", styles["H1x"]), p("Backend tests: 10/10 passed. Traceability matrix: 120/120 passed. Frontend production build: passed. Credential scan: passed. Submission generated-artifact scan: passed. Tests cover parser behavior, RAG metadata, SQLite persistence, risk/redline generation, Copilot validation, login, signup, password policy, duplicate accounts and role restrictions.", styles["Bodyx"])]
    story += [p("10. Known boundaries", styles["H1x"]), p("Scanned image-only PDFs need OCR, which is outside this POC. Semantic retrieval requires the optional embedding runtime/model; TF-IDF fallback keeps the demo runnable. Role enforcement is suitable for a controlled POC; production deployment should connect to an identity provider, add audit logging, encryption, malware scanning and retention controls. AI output is advisory only.", styles["Bodyx"])]
    story += [Spacer(1, 8*mm), p("ClauseWise - Complete Solution Submission", styles["CoverSub"])]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#8090A3"))
        canvas.drawString(18*mm, 9*mm, "ClauseWise | Problem Statement 3B")
        canvas.drawRightString(A4[0] - 18*mm, 9*mm, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    build()
