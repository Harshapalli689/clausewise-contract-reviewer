import os, uuid, json, secrets, time
from pathlib import Path
from flask import Blueprint, request, jsonify, current_app, send_file
from .db import connect
from .services.document_service import extract_text, split_clauses, privacy_flags
from .services.retrieval_service import retrieve, retrieve_with_metadata, index_playbook
from .services.llm_service import analyze, chat_response
from .services.auth_service import PASSWORD_POLICY, configured_users, hash_password, password_errors, valid_email, verify_password

api = Blueprint("api", __name__)
SESSIONS = {}


def auth_session():
    header = request.headers.get("Authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    session = SESSIONS.get(token)
    if not session or session["expires_at"] < time.time():
        if token:
            SESSIONS.pop(token, None)
        return None
    return session


def issue_session(email, role, mode="authenticated"):
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = {"email": email, "role": role, "expires_at": time.time() + 8 * 3600}
    return {"token": token, "email": email, "role": role, "mode": mode, "expires_in": 8 * 3600}

def require_role(*allowed):
    def decorator(fn):
        def wrapped(*args, **kwargs):
            if current_app.config.get("AUTH_REQUIRED"):
                session = auth_session()
                if not session:
                    return jsonify({"error": "Login required or session expired."}), 401
                if session["role"] not in allowed:
                    return jsonify({"error": "This action requires an authorized role."}), 403
            return fn(*args, **kwargs)
        wrapped.__name__ = fn.__name__
        return wrapped
    return decorator


@api.get("/auth/status")
def auth_status():
    return jsonify({"required": bool(current_app.config.get("AUTH_REQUIRED")), "password_policy": PASSWORD_POLICY})


@api.post("/auth/login")
def login():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    requested_role = body.get("role") or "legal_reviewer"
    if not valid_email(email):
        return jsonify({"error": "Enter a valid work email address."}), 400
    errors = password_errors(password)
    if errors:
        return jsonify({"error": "Password must contain " + ", ".join(errors) + "."}), 400
    users = configured_users(current_app.config.get("AUTH_USERS_JSON", "{}"))
    with connect(current_app.config["DATABASE_PATH"]) as c:
        stored = c.execute("SELECT email, role, password_hash FROM users WHERE email=?", (email,)).fetchone()
    record = dict(stored) if stored else users.get(email)
    if record:
        if not verify_password(password, record.get("password_hash", "")):
            return jsonify({"error": "Invalid email or password."}), 401
        role = record.get("role", "legal_reviewer")
        mode = "authenticated"
    elif current_app.config.get("AUTH_REQUIRED"):
        return jsonify({"error": "Invalid email or password."}), 401
    else:
        # Backward-compatible local demo mode: strong password format is still
        # required, while real identity verification is opt-in via AUTH_REQUIRED.
        role = requested_role
        mode = "demo"
    if role not in {"legal_admin", "legal_reviewer", "procurement"}:
        return jsonify({"error": "Unsupported role."}), 400
    return jsonify(issue_session(email, role, mode))


@api.post("/auth/signup")
def signup():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    role = body.get("role") or "legal_reviewer"
    if not valid_email(email):
        return jsonify({"error": "Enter a valid work email address."}), 400
    errors = password_errors(password)
    if errors:
        return jsonify({"error": "Password must contain " + ", ".join(errors) + "."}), 400
    allowed_roles = {"legal_reviewer", "procurement"}
    if not current_app.config.get("AUTH_REQUIRED"):
        allowed_roles.add("legal_admin")
    if role not in allowed_roles:
        return jsonify({"error": "Self-service signup is limited to Legal Reviewer or Procurement Viewer. Legal Admin must be provisioned by an administrator."}), 403
    try:
        with connect(current_app.config["DATABASE_PATH"]) as c:
            c.execute("INSERT INTO users(email, role, password_hash) VALUES(?,?,?)", (email, role, hash_password(password)))
            c.commit()
    except Exception as exc:
        if "UNIQUE" in str(exc).upper():
            return jsonify({"error": "An account with this email already exists. Sign in instead."}), 409
        return jsonify({"error": "Could not create the account."}), 500
    return jsonify(issue_session(email, role, "authenticated")), 201


@api.post("/auth/logout")
def logout():
    header = request.headers.get("Authorization", "")
    token = header[7:].strip() if header.lower().startswith("bearer ") else ""
    SESSIONS.pop(token, None)
    return jsonify({"message": "Logged out"})

def save_upload(file):
    if not file or not file.filename:
        raise ValueError("Please select a file.")
    ext = Path(file.filename).suffix.lower()
    if ext not in {".pdf", ".docx", ".txt", ".md"}:
        raise ValueError("Supported formats: PDF, DOCX, TXT and Markdown.")
    name = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(current_app.config["UPLOAD_DIR"], name)
    file.save(path)
    return path

@api.get("/health")
def health():
    return jsonify({"status":"ok", "mode":"mock" if current_app.config["MOCK_MODE"] else "claude"})

@api.post("/playbook/upload")
@require_role("legal_admin")
def upload_playbook():
    try:
        path = save_upload(request.files.get("file"))
        text = extract_text(path)
        if len(text) < 40: raise ValueError("Could not extract enough text from the playbook.")
        with connect(current_app.config["DATABASE_PATH"]) as c:
            c.execute("UPDATE playbook SET is_active=0 WHERE is_active=1")
            previous = c.execute("SELECT COALESCE(MAX(version),0) FROM playbook").fetchone()[0]
            c.execute("INSERT INTO playbook(filename,text_content,version,is_active,uploaded_by) VALUES(?,?,?,1,?)",
                      (request.files["file"].filename, text, previous + 1, request.headers.get("X-User", "local-user")))
            c.commit()
        indexed = index_playbook(text)
        return jsonify({"message":"Playbook uploaded and indexed for local retrieval.", "filename":request.files["file"].filename, "characters":len(text), **indexed})
    except Exception as e:
        return jsonify({"error":str(e)}), 400

@api.get("/playbook/status")
def playbook_status():
    with connect(current_app.config["DATABASE_PATH"]) as c:
        row = c.execute("SELECT filename, version, uploaded_by, created_at, length(text_content) AS characters FROM playbook WHERE is_active=1 ORDER BY id DESC LIMIT 1").fetchone()
    return jsonify(dict(row) if row else {"filename":None, "characters":0, "version":0})

@api.post("/contracts/upload")
def upload_contract():
    try:
        file = request.files.get("file")
        path = save_upload(file)
        text = extract_text(path)
        if len(text) < 40: raise ValueError("Could not extract enough text from the contract. Scanned PDFs are not supported in this POC.")
        name = file.filename
        doc_type = "NDA" if "nda" in name.lower() else ("MSA" if "msa" in name.lower() else "Contract")
        with connect(current_app.config["DATABASE_PATH"]) as c:
            cur = c.execute("INSERT INTO contracts(filename,doc_type,text_content,status) VALUES(?,?,?,'uploaded')",(name,doc_type,text))
            cid = cur.lastrowid; c.commit()
        clauses = split_clauses(text)
        return jsonify({"contract_id":cid, "filename":name, "doc_type":doc_type, "characters":len(text), "privacy_flags": privacy_flags(text),
                        "clause_count":len(clauses), "clauses":[{"title":x["title"],"preview":x["text"][:220]} for x in clauses]})
    except Exception as e:
        return jsonify({"error":str(e)}), 400

@api.post("/contracts/analyze")
def analyze_contract():
    body = request.get_json(silent=True) or {}
    cid = body.get("contract_id")
    if not cid: return jsonify({"error":"contract_id is required"}), 400
    with connect(current_app.config["DATABASE_PATH"]) as c:
        contract = c.execute("SELECT * FROM contracts WHERE id=?",(cid,)).fetchone()
        pb = c.execute("SELECT text_content FROM playbook WHERE is_active=1 ORDER BY id DESC LIMIT 1").fetchone()
    if not contract: return jsonify({"error":"Contract not found"}), 404
    if not pb: return jsonify({"error":"Upload the internal Legal Negotiation Playbook before analysis."}), 400
    try:
        clauses = split_clauses(contract["text_content"])
        retrieved_meta = [retrieve_with_metadata(clause["title"] + " " + clause["text"], pb["text_content"]) for clause in clauses]
        retrieved = [[item["text"] for item in evidence] for evidence in retrieved_meta]
        result = analyze(clauses, retrieved)
        result["contract_id"] = cid
        result["filename"] = contract["filename"]
        order = {"High":3,"Medium":2,"Low":1}
        for item in result.get("clauses", []):
            item.setdefault("risk","Medium"); item.setdefault("status","Needs Review")
            item.setdefault("clause_id",f"C{len(result.get('clauses',[]))}")
            item.setdefault("clause_title","Untitled clause")
            item.setdefault("explanation","Review required.")
            item.setdefault("approval_status", "Pending Legal Approval")
        for i, item in enumerate(result.get("clauses", [])):
            evidence = retrieved_meta[i] if i < len(retrieved_meta) else []
            item["retrieved_evidence"] = evidence
            item["playbook_coverage"] = "Direct evidence" if any(x.get("score", 0) > 0 for x in evidence) else "No direct rule found"
        result["risk_counts"] = {k:sum(1 for x in result.get("clauses",[]) if x.get("risk")==k) for k in ["High","Medium","Low"]}
        covered = sum(1 for x in result.get("clauses", []) if x.get("playbook_coverage") == "Direct evidence")
        result["evaluation"] = {"clause_count": len(result.get("clauses", [])), "covered_clause_count": covered, "coverage_percent": round(covered / max(len(result.get("clauses", [])), 1) * 100, 1), "retrieval_mode": next((x.get("retriever", "tfidf") for group in retrieved_meta for x in group if x.get("retriever")), "tfidf")}
        result["privacy_flags"] = privacy_flags(contract["text_content"])
        with connect(current_app.config["DATABASE_PATH"]) as c:
            c.execute("UPDATE contracts SET status='analyzed', result_json=? WHERE id=?",(json.dumps(result),cid)); c.commit()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error":f"Analysis failed: {e}"}), 502

@api.get("/contracts/history")
def history():
    with connect(current_app.config["DATABASE_PATH"]) as c:
        rows = c.execute("SELECT id,filename,doc_type,status,created_at,result_json FROM contracts ORDER BY id DESC LIMIT 50").fetchall()
    out=[]
    for r in rows:
        d=dict(r); result=json.loads(d.pop("result_json") or "{}")
        d["overall_risk"]=result.get("overall_risk","—")
        out.append(d)
    return jsonify(out)

@api.get("/contracts/<int:cid>/report")
def report(cid):
    with connect(current_app.config["DATABASE_PATH"]) as c:
        row=c.execute("SELECT * FROM contracts WHERE id=?",(cid,)).fetchone()
    if not row: return jsonify({"error":"Contract not found"}),404
    if not row["result_json"]: return jsonify({"error":"Contract has not been analyzed"}),400
    return jsonify(json.loads(row["result_json"]))

@api.post("/contracts/<int:cid>/redlines")
def redlines(cid):
    # Redlines are included in analysis. This endpoint returns selected/all redline items
    # without another LLM call, conserving API credits.
    with connect(current_app.config["DATABASE_PATH"]) as c:
        row=c.execute("SELECT result_json FROM contracts WHERE id=?",(cid,)).fetchone()
    if not row: return jsonify({"error":"Contract not found"}),404
    result=json.loads(row["result_json"] or "{}")
    if not result: return jsonify({"error":"Analyze contract first"}),400
    selected=(request.get_json(silent=True) or {}).get("clause_ids")
    items=[x for x in result.get("clauses",[]) if not selected or x.get("clause_id") in selected]
    return jsonify({"contract_id":cid,"redlines":items})

@api.post("/contracts/<int:cid>/clauses/<clause_id>/approval")
@require_role("legal_admin", "legal_reviewer")
def clause_approval(cid, clause_id):
    body = request.get_json(silent=True) or {}
    status = body.get("approval_status")
    if status not in {"Approved", "Needs Changes", "Pending Legal Approval"}:
        return jsonify({"error": "approval_status must be Approved, Needs Changes or Pending Legal Approval"}), 400
    with connect(current_app.config["DATABASE_PATH"]) as c:
        row = c.execute("SELECT result_json FROM contracts WHERE id=?", (cid,)).fetchone()
        if not row: return jsonify({"error":"Contract not found"}), 404
        result = json.loads(row["result_json"] or "{}")
        found = False
        for item in result.get("clauses", []):
            if item.get("clause_id") == clause_id:
                item["approval_status"] = status; found = True
        if not found: return jsonify({"error":"Clause not found"}), 404
        c.execute("UPDATE contracts SET result_json=? WHERE id=?", (json.dumps(result), cid)); c.commit()
    return jsonify({"contract_id": cid, "clause_id": clause_id, "approval_status": status})

@api.post("/chat")
def chat():
    body = request.get_json(silent=True) or {}
    message = (body.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400
    if len(message) > 4000:
        return jsonify({"error": "message is too long"}), 400
    cid = body.get("contract_id")
    with connect(current_app.config["DATABASE_PATH"]) as c:
        pb = c.execute("SELECT text_content FROM playbook WHERE is_active=1 ORDER BY id DESC LIMIT 1").fetchone()
        contract = c.execute("SELECT filename, result_json FROM contracts WHERE id=?", (cid,)).fetchone() if cid else None
    if not pb:
        return jsonify({"error": "Upload the internal Legal Negotiation Playbook before using the copilot."}), 400
    review = {}
    if contract and contract["result_json"]:
        review = json.loads(contract["result_json"])
    excerpts = retrieve(message, pb["text_content"], top_k=4)
    context = {"playbook_excerpts": excerpts, "review": review, "contract_filename": contract["filename"] if contract else None}
    try:
        reply = chat_response(message, context)
        return jsonify({"reply": reply, "mode": "mock" if current_app.config["MOCK_MODE"] else "claude", "contract_id": cid})
    except Exception as e:
        return jsonify({"error": f"Copilot failed: {e}"}), 502
