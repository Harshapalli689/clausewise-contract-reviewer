# Submission Supporting Files

## Required supporting artifacts

| Artifact | Purpose |
|---|---|
| `README.md` | Product overview, startup, API and limitations |
| `requirements.txt` | Root installation entry point for backend dependencies |
| `docs/01_END_TO_END_SOLUTION.md` | Architecture, demo sequence, RAG and safety boundary |
| `docs/02_FEATURE_DELTA_AND_INNOVATION.md` | Existing-vs-new capability comparison and innovation notes |
| `docs/03_TRACEABILITY_MATRIX_120.md` | Human-readable 120-check trace matrix |
| `docs/05_REVIEW_COPILOT_END_TO_END.md` | Copilot UI, API, grounding, safety and validation guide |
| `docs/CLAUSEWISE_COMPLETE_SOLUTION_SUBMISSION.pdf` | Jury-facing complete solution guide |
| `docs/trace_matrix_results.csv` | Machine-readable matrix results |
| `backend/tests/test_pipeline.py` | Automated parser, RAG, storage, analysis, redline and copilot tests |
| `backend/requirements-semantic.txt` | Optional ChromaDB and sentence-transformer profile |
| `sample_data/01_INTERNAL_LEGAL_NEGOTIATION_PLAYBOOK.md` | Synthetic internal negotiation playbook |
| `sample_data/02_SAMPLE_VENDOR_NDA_HIGH_RISK.md` | High-risk NDA demo |
| `sample_data/03_SAMPLE_VENDOR_NDA_STANDARD.md` | Standard NDA demo |
| `sample_data/04_SAMPLE_VENDOR_MSA.md` | MSA demo |
| `sample_data/05_SAMPLE_VENDOR_NDA_RESTRICTED_DATA.md` | Synthetic restricted-data validation demo |
| `frontend/src/App.jsx` | Review UI, roles, Recent Reviews, Support and Copilot |
| `backend/app/services/retrieval_service.py` | Chunking, semantic retrieval and TF-IDF fallback |
| `backend/app/services/llm_service.py` | Claude analysis and Copilot integration |
| `tools/create_auth_hash.py` | Strong-password PBKDF2 setup helper for authenticated demos |
| `tools/create_solution_pdf.py` | Reproducible PDF generator for the complete solution guide |

## Submission hygiene

Before copying to the final `<employee_id>_3B` folder:

1. Do not copy `frontend/node_modules/`.
2. Do not copy `frontend/dist/` unless the submission portal explicitly requests build output.
3. Do not copy `backend/.venv/`.
4. Do not copy `backend/.env`; provide `.env.example` only and configure credentials locally.
5. Do not copy generated SQLite databases or uploaded files containing real contracts.
6. Keep all recent source, test, sample and documentation changes.
7. Run the 120-check trace matrix immediately before submission.

## Local demo signup credentials

The login page includes **Need an account? Sign up** and **Use sample** buttons. These synthetic accounts are for the local POC only:

| Role | Email | Password |
|---|---|---|
| Legal Admin | `admin.demo@clausewise.local` | `ClauseWiseAdmin!2026` |
| Legal Reviewer | `reviewer.demo@clausewise.local` | `ClauseWiseReview!2026` |
| Procurement Viewer | `procurement.demo@clausewise.local` | `ClauseWiseProcure!2026` |

Select a sample, click **Create account**, and the account is stored in local SQLite. Do not reuse these values outside this POC. In strict `AUTH_REQUIRED=true` mode, Legal Admin provisioning is administrator-controlled.

## Contact Support and Review Copilot

The Contact Support page directs users to Review Copilot first. Open a saved review, click **Review Copilot**, and ask:

- `What should I fix first?`
- `Explain the High-risk clauses.`
- `Which playbook rules support the redlines?`

Verify the response against the clause evidence and playbook basis. If escalation is still needed, copy the support template and include only the review ID, Copilot question, expected behavior and observed behavior. Never include contract text, passwords or API keys.

## Evidence status

The local deterministic trace matrix currently reports **120/120 PASS**. It validates parser behavior, retrieval, SQLite persistence, risk analysis, redline generation, API flow, validation responses and the mock Copilot path. Live Claude model checks should be recorded separately with the date, model ID and environment, without including API keys or contract contents in the submission.
