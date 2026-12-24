# ClauseWise: Existing Solution vs. Added Capabilities

## Purpose

This document records what was present in the original end-to-end ClauseWise proof of concept and what was added for the 3B Vendor Contract Redline & Playbook Reviewer submission. It is intended to help reviewers quickly understand the product evolution, safeguards, and innovation areas.

## Existing baseline

The original implementation already provided the core happy path:

- Flask backend with SQLite persistence.
- React/Vite frontend.
- Upload of Markdown, TXT, DOCX, and PDF contracts.
- Markdown-heading clause extraction.
- Internal playbook upload and local retrieval.
- Claude API integration with a mock mode for offline demos.
- Clause-level risk analysis and suggested redline wording.
- Basic review history and JSON report retrieval.

## Newly added capabilities

| Area | Existing baseline | Added capability | Value to the legal/procurement user |
|---|---|---|---|
| Review navigation | Upload and result flow | Dedicated Review Detail and Recent Reviews pages | Users can reopen a completed review without being dropped into an unrelated page. |
| Reports | Primarily JSON-oriented output | Plain-English report, Markdown download, Print/PDF action, and JSON export | Results are easier to share with counsel and procurement stakeholders. |
| Evidence | Retrieved text was available to the analysis path | Traceable chunk IDs, retrieval scores, evidence excerpts, and coverage percentage | Reviewers can see why a clause was flagged and whether the playbook actually covered it. |
| Retrieval | Lightweight local retrieval | Optional persistent ChromaDB + sentence-transformer semantic retrieval with TF-IDF fallback | The same application supports a stronger semantic index while preserving a dependency-light demo path. |
| Playbook governance | Anyone using the UI could upload a playbook | Role-aware Legal Admin upload, version number, active version, uploader, and status endpoint | Playbook changes become visible and controllable instead of silently replacing policy. |
| Human review | AI result displayed for inspection | Clause approval state: Pending Legal Approval, Approved, or Needs Changes | AI suggestions remain advisory and counsel can record the decision. |
| Access control | No role distinction | Legal Admin, Legal Reviewer, and Procurement Viewer navigation; optional backend `AUTH_REQUIRED=true` enforcement | Users see only the workflows relevant to their role. |
| Copilot | No conversational review assistant | Review Copilot grounded in the active playbook and selected review | Users can ask what to fix first, explain high-risk clauses, or show policy basis. |
| Data safety | Upload and model call were not visibly differentiated | Privacy flags for email, identity, payment-card, and credential-like patterns plus an approval warning | Users receive a practical reminder before sending sensitive content to an external model. |
| Explainability | Risk label and generated wording | Plain-English commercial exposure, negotiation action, policy basis, visual redline, and approval status | The output is actionable rather than a black-box score. |
| Support | No in-product support workflow | Contact Support page with service checks and a safe issue template | Troubleshooting can be escalated without copying contract contents or credentials. |
| Evaluation | A small functional test set | Unit tests plus a 120-check traceability matrix covering parser, RAG, persistence, API, Copilot, validation, and regression checks | The submission has repeatable evidence instead of only a visual demo. |

## Innovative ideas added

### 1. Evidence coverage as a review quality signal

Clause risk is shown together with `coverage_percent` and per-clause evidence. This distinguishes “high risk with a direct policy rule” from “high risk that needs human investigation because no direct rule was retrieved.” That is more useful than presenting a single unexplained confidence score.

### 2. Playbook-first Copilot

The Copilot is deliberately grounded in the active playbook, retrieved excerpts, and the saved review. It is positioned as a negotiation assistant that explains findings and next actions, not as an independent legal authority.

### 3. Human-in-the-loop redline workflow

Every suggested redline is marked as requiring legal approval. Counsel can approve or request changes per clause, leaving a decision trail in the saved report. This creates a safer bridge between model output and an actual negotiation package.

### 4. Safe degradation for demo environments

The semantic retrieval implementation uses ChromaDB and sentence-transformer embeddings when installed. If those heavier dependencies are unavailable, the same API falls back to deterministic TF-IDF retrieval. This keeps the application runnable in restricted environments without hiding the production-ready semantic path.

### 5. Restricted-data guardrails

The upload response identifies common sensitive-data patterns and the interface displays a warning before model analysis. This does not claim to be a complete DLP system; it is an explicit, useful checkpoint for a POC.

## Validation evidence

The current validation run produced:

- Backend unit tests: **8/8 passed**.
- Traceability matrix: **120/120 passed**.
- Frontend Vite production build: **passed**.
- Submission credential scan: **passed**.
- Submission generated-artifact scan: **passed**.

The detailed matrix is in [`03_TRACEABILITY_MATRIX_120.md`](03_TRACEABILITY_MATRIX_120.md), with machine-readable results in [`trace_matrix_results.csv`](trace_matrix_results.csv).

## Known boundaries

- Semantic retrieval is optional at runtime because ChromaDB and sentence-transformer dependencies may require a large PyTorch installation. The lightweight fallback remains enabled by default.
- Scanned/image-only PDFs are rejected because OCR is outside this POC.
- The role system is a demo authorization boundary based on request headers; production deployment should connect it to the organization’s identity provider.
- AI output remains advisory and requires qualified legal review.
