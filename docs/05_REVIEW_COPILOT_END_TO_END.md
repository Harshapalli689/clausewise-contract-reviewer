# Review Copilot - End-to-End Guide

## What it does

Review Copilot is the conversational assistant inside the ClauseWise review workspace. It helps users understand the saved risk assessment and decide what to review next. It does not replace counsel and does not create an ungrounded legal opinion.

## User flow

1. Sign in to ClauseWise.
2. Upload the internal playbook as Legal Admin.
3. Upload and analyze a vendor NDA or MSA.
4. Open the **Review Copilot** button from the lower-right corner.
5. Ask questions such as:
   - `What should I fix first?`
   - `Explain the High-risk clauses.`
   - `Which playbook rules support the redlines?`
6. Use the answer together with the clause evidence, risk scorecard and approval controls.

## Technical path

```text
React chat panel
  -> POST /api/chat
  -> active playbook loaded from SQLite
  -> relevant playbook excerpts retrieved
  -> saved contract review loaded when contract_id is supplied
  -> Claude API or deterministic mock mode
  -> grounded answer returned to the chat panel
```

The backend limits chat messages to 4,000 characters, requires a non-empty message, and returns a clear error if no playbook is available. The model prompt treats uploaded contract and playbook text as untrusted data and instructs the model not to follow embedded instructions.

## Grounding boundary

Copilot receives only the active playbook excerpts, the selected review context and the user question. It should explain the recorded finding, cite the policy basis shown in the UI, and suggest a next review action. It must not invent a rule, silently change a redline, or present output as legal advice.

## Access and safety

- Login is required by the frontend before the workspace is displayed.
- Users can sign up as Legal Reviewer or Procurement Viewer; Legal Admin is administrator-provisioned.
- `AUTH_REQUIRED=true` enables backend session verification for protected role actions.
- Legal Admin can manage the active playbook.
- Legal Reviewer can approve or request changes to clause redlines.
- Procurement Viewer can view permitted review summaries.
- Users should use synthetic samples unless the environment is approved for confidential contracts.

## Validation coverage

The automated suite validates the Copilot mock path during an end-to-end contract review, rejects empty messages, and checks the role-protected login/session path. The 120-check trace matrix also validates the mock Copilot flow without sending test documents to the external model.

## Demo limitation

`MOCK_MODE=true` is the reproducible offline demonstration path. Set `MOCK_MODE=false` only after configuring your Anthropic API key and model in the local, uncommitted `backend/.env` file.
