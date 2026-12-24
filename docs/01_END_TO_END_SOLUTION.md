# ClauseWise - Playbook-First Contract Review

## 1. Solution purpose

ClauseWise helps Legal and Procurement review synthetic or approved vendor NDAs/MSAs against an internal Legal Negotiation Playbook. It extracts clause sections, retrieves policy evidence, scores commercial risk, explains the exposure in plain English, and proposes redline language for counsel approval.

## 2. End-to-end flow

```text
React/Vite upload
  -> Flask file validation and extraction
  -> SQLite stores playbook and contract text
  -> Markdown headings / numbered sections become clause records
  -> playbook paragraphs become retrieval chunks
  -> semantic ChromaDB retrieval selects evidence, or TF-IDF fallback when unavailable
  -> Claude API receives clause + retrieved playbook evidence
  -> risk, explanation, playbook basis and redline are normalized
  -> SQLite stores the review result
  -> React scorecard, copilot, readable report and history display the result
```

## 3. Components

| Component | Implementation |
|---|---|
| Frontend | React 18, Vite, Recharts, Lucide |
| Backend | Flask, Flask-CORS |
| Persistence | SQLite under `backend/instance/reviews.db` |
| Document extraction | Markdown/TXT, `pypdf`, `python-docx` |
| Retrieval | Persistent ChromaDB + sentence-transformer embeddings when installed; TF-IDF fallback |
| Model | Anthropic Claude (Messages API) |
| Copilot | `/api/chat`, grounded with retrieved playbook excerpts and review context |
| Roles | Local UI roles plus optional backend `AUTH_REQUIRED=true` enforcement |

## 4. Start the solution

Backend terminal:

```bash
cd backend
source .venv/bin/activate
python run.py
```

Frontend terminal:

```bash
conda activate clausewise-node
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### Signup instructions

On the login screen, click **Need an account? Sign up**. Enter a work email, choose a role, enter a password that meets all displayed requirements, and click **Create account**. In the default local demo, Legal Admin signup is available; strict authenticated mode reserves Legal Admin provisioning for an administrator.

For a quick local demo, the signup screen includes **Use sample** buttons for all three roles. Select a sample, then click **Create account**. These are synthetic POC credentials only.

## 5. Recommended demo sequence

1. Select **Legal Admin** from the role selector.
2. Open **Legal Playbook** and upload `sample_data/01_INTERNAL_LEGAL_NEGOTIATION_PLAYBOOK.md`.
3. Open **Review Contract**.
4. Upload `sample_data/02_SAMPLE_VENDOR_NDA_HIGH_RISK.md` or `sample_data/05_SAMPLE_VENDOR_NDA_RESTRICTED_DATA.md`.
5. Click **Upload & extract clauses**.
6. Click **Analyze contract with AI**.
7. Review High, Medium and Low risk sections.
8. Open the **Review Copilot** and ask `What should I fix first?`.
9. Use **Download readable report** or **Print / PDF**.
10. Open **Recent Reviews** or **Review History** to reopen the result.

## 6. Restricted-data demo sample

`05_SAMPLE_VENDOR_NDA_RESTRICTED_DATA.md` is synthetic and contains no real personal data. It intentionally covers restricted-data categories, security controls, incident notification, subprocessors, cross-border transfers, retention, audit evidence and uncapped liability.

## 7. RAG behavior

The source playbook is stored in SQLite and chunked into stable IDs such as `PB-001`. With the optional semantic profile installed, chunks are embedded with `all-MiniLM-L6-v2` and upserted into a persistent ChromaDB collection. Each clause query retrieves top-k chunks with similarity scores, section labels and retriever mode. If semantic dependencies are unavailable, the same interface safely falls back to TF-IDF/cosine retrieval so the existing demo remains runnable.

Install the optional semantic profile when desired:

```bash
backend/.venv/bin/pip install -r backend/requirements-semantic.txt
```

Then set `RETRIEVAL_MODE=semantic` or leave `RETRIEVAL_MODE=auto` for semantic-first fallback behavior.

## 8. Access and safety boundaries

The role selector controls visible pages and playbook upload in this local demo. `AUTH_REQUIRED=true` adds a backend role check for controlled demonstrations, but it is not a complete identity system. Before multi-user or production deployment, add identity, sessions, server-side authorization, audit logging, encryption, malware scanning and retention controls. AI output is negotiation support and must be approved by qualified counsel.

## 9. Verification commands

Run the focused tests:

```bash
PYTHONPATH=backend backend/.venv/bin/python -m unittest discover -s backend/tests -v
```

Run the 120-check trace matrix:

```bash
PYTHONPATH=backend backend/.venv/bin/python tools/run_trace_matrix.py
```

Build the frontend:

```bash
cd frontend
conda run -n clausewise-node npm run build
```

The latest local matrix is recorded in `docs/03_TRACEABILITY_MATRIX_120.md` and `docs/trace_matrix_results.csv`.
