# AI Vendor Contract Redline & Playbook Reviewer (ClauseWise)

A runnable React + Flask POC for reviewing vendor NDAs/MSAs against an internal negotiation playbook.

## What works
- Upload a Markdown/PDF/DOCX playbook and index it locally.
- Upload a PDF/DOCX/TXT/Markdown contract.
- Extract text and split it into clause-like sections using headings and keyword heuristics.
- Retrieve relevant playbook passages locally using TF-IDF (no embedding/API credits required).
- Analyze clauses using the Claude (Anthropic API) **or** deterministic mock mode.
- Generate suggested redline wording and explanations.
- Persist review history and reports in SQLite.
- Download a JSON review report.
- Sign in with strong-password validation and role-based workspace access.
- Create Legal Reviewer or Procurement Viewer accounts from the signup page; Legal Admin accounts are administrator-provisioned.
- Ask the playbook-grounded Review Copilot for explanations and next actions.

> This is a proof of concept, not legal advice. AI suggestions must be reviewed and approved by qualified counsel. Do not upload confidential contracts to an unapproved environment.

## Quick start

### Signup instructions

When the frontend opens, click **Need an account? Sign up**, enter a work email, choose a workspace role, and create a password meeting the displayed strong-password rules. Click **Create account**; the account is stored securely in the local SQLite database and you are signed in automatically. In the default local demo, all three roles can be selected. In strict `AUTH_REQUIRED=true` mode, Legal Admin accounts are created by an administrator using the PBKDF2 setup helper described below.

The signup screen also provides local-only sample values for Legal Admin, Legal Reviewer and Procurement Viewer. Click **Use sample**, then click **Create account**. These sample credentials are for this POC only and must not be reused elsewhere.

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python run.py
```
Backend: http://localhost:5000

The backend starts in `MOCK_MODE=true` by default. It works without an API key.

### 2. Frontend
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Frontend: http://localhost:5173

## Connect Claude
Edit `backend/.env`:
```env
MOCK_MODE=false
ANTHROPIC_API_KEY=your_key_here
ANTHROPIC_MODEL=claude-sonnet-5-5
RETRIEVAL_MODE=auto
CHROMA_PATH=instance/chroma
CHROMA_COLLECTION=legal_playbook
EMBEDDING_MODEL=all-MiniLM-L6-v2
AUTH_REQUIRED=false
AUTH_USERS_JSON={}
```
For a controlled authenticated demo, set `AUTH_REQUIRED=true` and generate an administrator PBKDF2 user record with `python tools/create_auth_hash.py --email admin@company.com --role legal_admin`. Store the returned JSON in `AUTH_USERS_JSON`; never store plaintext passwords in source control. New Legal Reviewer and Procurement Viewer accounts can be created through the signup page and are stored as PBKDF2 hashes in SQLite.
The backend calls the Anthropic Messages API through the official `anthropic` SDK. Never commit `.env` or expose the key in React.

## API endpoints
- `GET /api/health`
- `POST /api/playbook/upload` multipart field `file`
- `GET /api/playbook/status`
- `POST /api/contracts/upload` multipart field `file`
- `POST /api/contracts/analyze` JSON `{ "contract_id": 1 }`
- `GET /api/contracts/history`
- `GET /api/contracts/<id>/report`
- `POST /api/contracts/<id>/redlines` (returns stored redlines; optional JSON `{ "clause_ids": ["..."] }`)
- `POST /api/chat` JSON `{ "message": "What should I fix first?", "contract_id": 1 }` for playbook-grounded Review Copilot answers
- `POST /api/auth/login` JSON `{ "email": "...", "password": "...", "role": "..." }`
- `POST /api/auth/logout`

## Sample data
- `sample_data/01_INTERNAL_LEGAL_NEGOTIATION_PLAYBOOK.md`
- `sample_data/02_SAMPLE_VENDOR_NDA_HIGH_RISK.md`
- `sample_data/03_SAMPLE_VENDOR_NDA_STANDARD.md`
- `sample_data/04_SAMPLE_VENDOR_MSA.md`
- `sample_data/05_SAMPLE_VENDOR_NDA_RESTRICTED_DATA.md`

Upload the playbook first, then upload a sample contract and click **Analyze contract**.

## Notes / limitations
- PDF/DOCX parsing uses `pypdf` and `python-docx`. Scanned PDFs need OCR, which is not included.
- Clause extraction is heuristic and should be validated against your document formats.
- Retrieval uses persistent ChromaDB plus sentence-transformer embeddings when the optional semantic profile is installed and `RETRIEVAL_MODE=semantic` or `auto`; it safely falls back to local TF-IDF cosine similarity when semantic dependencies are unavailable.
- Mock mode returns deterministic example assessments so the whole demo can run without consuming model credits.
- The API call is made once per contract analysis; redline regeneration is on demand.
- Uploaded files are stored under `backend/uploads/`. Add authentication, access control, encryption, malware scanning, retention policies and audit controls before any real deployment.

## RAG pipeline and tests

The RAG path is designed for both a dependency-light demo and a semantic deployment:

1. The uploaded playbook text is persisted in SQLite (`playbook.text_content`).
2. At upload and analysis time, the playbook is split into paragraph-sized chunks with traceable IDs.
3. When the optional semantic profile is installed, ChromaDB stores embeddings and semantic similarity retrieves the most relevant chunks. Otherwise, TF-IDF plus cosine similarity provides the deterministic local fallback.
4. The retrieved evidence, clause text and playbook-only instructions are sent to the Claude API, or to deterministic mock analysis when `MOCK_MODE=true`.
5. The result is persisted with the contract and includes risk, explanation, playbook basis and suggested redline.

Run the regression tests from the repository root:

```bash
PYTHONPATH=backend backend/.venv/bin/python -m unittest discover -s backend/tests -v
```

The tests cover Markdown clause chunking, playbook retrieval metadata, SQLite persistence, role enforcement, privacy flags, risk analysis, redline generation, Copilot validation and report persistence. The UI also provides a readable Markdown report and browser Print/PDF action; JSON remains available for machine use.

## Roles and copilot boundary

The UI includes three local demo roles: Legal Admin, Legal Reviewer and Procurement Viewer. They change visible navigation and Legal Admin is the only role shown as able to replace the active playbook. Set `AUTH_REQUIRED=true` to enforce the allowed role headers at the backend boundary for a controlled demo; production deployment should still connect this to identity, sessions and server-side authorization.

Review Copilot is grounded with the active playbook, retrieved excerpts and the selected review result. It is designed to explain findings and next actions, not provide legal advice or invent policy. See `docs/05_REVIEW_COPILOT_END_TO_END.md` for its complete UI, API, grounding and validation path.
