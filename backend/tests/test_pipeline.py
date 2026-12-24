import io
import json
import os
import sqlite3
import tempfile
import unittest

from app import create_app
from app.db import init_db
from app.services.document_service import privacy_flags, split_clauses
from app.services.llm_service import mock_analysis
from app.services.auth_service import hash_password
from app.services.retrieval_service import chunks, retrieve, retrieve_with_metadata


PLAYBOOK = """# Legal Negotiation Playbook

## Liability Cap
Mutual aggregate liability must be capped at fees paid or payable during the prior twelve months. Reject unlimited general liability.

## Intellectual Property
Each party retains ownership of pre-existing materials. Customer receives only the agreed paid-for deliverables and a necessary non-exclusive license.

## Confidentiality
Use confidential information only for the agreement purpose and disclose it only to representatives with a need to know.
"""

CONTRACT = """# Vendor NDA

## 1. Confidentiality
Recipient may use confidential information for any purpose and disclose it to any third party without restriction.

## 2. Liability
Recipient accepts unlimited liability for all damages with no cap.

## 3. Intellectual Property
All technology becomes the exclusive property of Vendor in perpetuity.
"""


class PipelineTests(unittest.TestCase):
    def setUp(self):
        # Keep automated tests deterministic and offline. Semantic retrieval is
        # covered by the metadata contract while the optional model download is
        # exercised separately in an environment that has the embedding model.
        self._retrieval_mode = os.environ.get("RETRIEVAL_MODE")
        os.environ["RETRIEVAL_MODE"] = "tfidf"

    def tearDown(self):
        if self._retrieval_mode is None:
            os.environ.pop("RETRIEVAL_MODE", None)
        else:
            os.environ["RETRIEVAL_MODE"] = self._retrieval_mode

    def test_markdown_headings_split_into_reviewable_clauses(self):
        clauses = split_clauses(CONTRACT)
        self.assertEqual([c["title"] for c in clauses], [
            "1. Confidentiality", "2. Liability", "3. Intellectual Property"
        ])

    def test_rag_chunks_and_retrieves_relevant_playbook_evidence(self):
        long_playbook = PLAYBOOK + "\n\n" + ("Additional negotiation guidance must be documented and approved. " * 30)
        playbook_chunks = chunks(long_playbook)
        self.assertGreaterEqual(len(playbook_chunks), 2)
        evidence = retrieve("unlimited liability and liability cap", PLAYBOOK)
        joined = " ".join(evidence).lower()
        self.assertIn("liability", joined)
        self.assertIn("capped", joined)

    def test_rag_metadata_contains_traceable_chunk_ids_and_scores(self):
        evidence = retrieve_with_metadata("liability cap", PLAYBOOK)
        self.assertTrue(evidence)
        self.assertTrue(all(item["chunk_id"].startswith("PB-") for item in evidence))
        self.assertTrue(all("score" in item and "text" in item for item in evidence))

    def test_privacy_flags_detect_restricted_contract_data(self):
        flags = privacy_flags("Contact counsel at legal@example.com. Card 4111 1111 1111 1111.")
        self.assertIn("email-like data", flags)
        self.assertIn("payment-card-like data", flags)

    def test_mock_analysis_generates_risk_and_redline(self):
        clauses = split_clauses(CONTRACT)
        result = mock_analysis(clauses, [[PLAYBOOK]] * len(clauses))
        self.assertEqual(result["overall_risk"], "High")
        self.assertEqual(len(result["clauses"]), 3)
        self.assertEqual(result["clauses"][1]["risk"], "High")
        self.assertIn("liability will exceed", result["clauses"][1]["suggested_redline"])

    def test_api_persists_playbook_contract_and_report(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app()
            app.config.update(
                TESTING=True,
                MOCK_MODE=True,
                DATABASE_PATH=os.path.join(temp, "reviews.db"),
                UPLOAD_DIR=os.path.join(temp, "uploads"),
            )
            os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
            init_db(app.config["DATABASE_PATH"])
            client = app.test_client()

            playbook_response = client.post(
                "/api/playbook/upload",
                data={"file": (io.BytesIO(PLAYBOOK.encode()), "playbook.md")},
                content_type="multipart/form-data",
            )
            self.assertEqual(playbook_response.status_code, 200)
            with sqlite3.connect(app.config["DATABASE_PATH"]) as connection:
                stored = connection.execute("SELECT text_content FROM playbook LIMIT 1").fetchone()
            self.assertIsNotNone(stored)
            self.assertIn("liability", stored[0].lower())

            upload_response = client.post(
                "/api/contracts/upload",
                data={"file": (io.BytesIO(CONTRACT.encode()), "vendor_nda.md")},
                content_type="multipart/form-data",
            )
            self.assertEqual(upload_response.status_code, 200)
            contract_id = upload_response.get_json()["contract_id"]
            self.assertEqual(upload_response.get_json()["clause_count"], 3)

            analysis_response = client.post("/api/contracts/analyze", json={"contract_id": contract_id})
            self.assertEqual(analysis_response.status_code, 200)
            result = analysis_response.get_json()
            self.assertEqual(result["mode"], "mock")
            self.assertEqual(result["overall_risk"], "High")
            self.assertTrue(all(item.get("playbook_basis") for item in result["clauses"]))
            self.assertIn("coverage_percent", result["evaluation"])

            report_response = client.get(f"/api/contracts/{contract_id}/report")
            self.assertEqual(report_response.status_code, 200)
            self.assertEqual(report_response.get_json()["contract_id"], contract_id)

            approval_response = client.post(
                f"/api/contracts/{contract_id}/clauses/C2/approval",
                json={"approval_status": "Needs Changes"},
            )
            self.assertEqual(approval_response.status_code, 200)
            self.assertEqual(approval_response.get_json()["approval_status"], "Needs Changes")

            chat_response = client.post(
                "/api/chat",
                json={"message": "What should I fix first?", "contract_id": contract_id},
            )
            self.assertEqual(chat_response.status_code, 200)
            self.assertIn("High-risk", chat_response.get_json()["reply"])

    def test_auth_required_allows_only_legal_admin_to_replace_playbook(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app()
            app.config.update(
                TESTING=True,
                AUTH_REQUIRED=True,
                AUTH_USERS_JSON=json.dumps({
                    "admin@example.com": {"role": "legal_admin", "password_hash": hash_password("StrongAdmin!2026")},
                    "reviewer@example.com": {"role": "legal_reviewer", "password_hash": hash_password("StrongReviewer!2026")},
                }),
                MOCK_MODE=True,
                DATABASE_PATH=os.path.join(temp, "reviews.db"),
                UPLOAD_DIR=os.path.join(temp, "uploads"),
            )
            os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
            init_db(app.config["DATABASE_PATH"])
            client = app.test_client()
            payload = {"file": (io.BytesIO(PLAYBOOK.encode()), "playbook.md")}

            admin_login = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "StrongAdmin!2026", "role": "legal_admin"})
            self.assertEqual(admin_login.status_code, 200)
            admin_token = admin_login.get_json()["token"]
            reviewer_login = client.post("/api/auth/login", json={"email": "reviewer@example.com", "password": "StrongReviewer!2026", "role": "legal_reviewer"})
            self.assertEqual(reviewer_login.status_code, 200)
            reviewer_token = reviewer_login.get_json()["token"]

            denied = client.post("/api/playbook/upload", data=payload, content_type="multipart/form-data")
            self.assertEqual(denied.status_code, 401)

            reviewer = client.post(
                "/api/playbook/upload",
                data={"file": (io.BytesIO(PLAYBOOK.encode()), "playbook.md")},
                headers={"Authorization": f"Bearer {reviewer_token}"},
                content_type="multipart/form-data",
            )
            self.assertEqual(reviewer.status_code, 403)

            allowed = client.post(
                "/api/playbook/upload",
                data={"file": (io.BytesIO(PLAYBOOK.encode()), "playbook.md")},
                headers={"Authorization": f"Bearer {admin_token}", "X-User": "test-admin"},
                content_type="multipart/form-data",
            )
            self.assertEqual(allowed.status_code, 200)
            self.assertTrue(allowed.get_json()["indexed"])
            status = client.get("/api/playbook/status").get_json()
            self.assertEqual(status["version"], 1)
            self.assertEqual(status["uploaded_by"], "test-admin")

    def test_login_rejects_weak_password_and_invalid_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app()
            app.config.update(
                TESTING=True,
                AUTH_REQUIRED=True,
                AUTH_USERS_JSON=json.dumps({"admin@example.com": {"role": "legal_admin", "password_hash": hash_password("StrongAdmin!2026")}}),
                DATABASE_PATH=os.path.join(temp, "reviews.db"),
            )
            init_db(app.config["DATABASE_PATH"])
            client = app.test_client()
            weak = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "short", "role": "legal_admin"})
            self.assertEqual(weak.status_code, 400)
            wrong = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "WrongPassword!2026", "role": "legal_admin"})
            self.assertEqual(wrong.status_code, 401)

    def test_signup_creates_hashed_non_admin_account_and_rejects_duplicate(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app()
            app.config.update(TESTING=True, AUTH_REQUIRED=True, DATABASE_PATH=os.path.join(temp, "reviews.db"))
            init_db(app.config["DATABASE_PATH"])
            client = app.test_client()
            created = client.post("/api/auth/signup", json={"email": "new@example.com", "password": "StrongSignup!2026", "role": "legal_reviewer"})
            self.assertEqual(created.status_code, 201)
            self.assertEqual(created.get_json()["role"], "legal_reviewer")
            duplicate = client.post("/api/auth/signup", json={"email": "new@example.com", "password": "StrongSignup!2026", "role": "legal_reviewer"})
            self.assertEqual(duplicate.status_code, 409)
            admin = client.post("/api/auth/signup", json={"email": "newadmin@example.com", "password": "StrongSignup!2026", "role": "legal_admin"})
            self.assertEqual(admin.status_code, 403)
            with sqlite3.connect(app.config["DATABASE_PATH"]) as connection:
                stored = connection.execute("SELECT password_hash FROM users WHERE email=?", ("new@example.com",)).fetchone()[0]
            self.assertTrue(stored.startswith("pbkdf2_sha256$"))
            self.assertNotEqual(stored, "StrongSignup!2026")

    def test_api_validation_rejects_empty_copilot_messages(self):
        with tempfile.TemporaryDirectory() as temp:
            app = create_app()
            app.config.update(TESTING=True, DATABASE_PATH=os.path.join(temp, "reviews.db"))
            init_db(app.config["DATABASE_PATH"])
            response = app.test_client().post("/api/chat", json={"message": "   "})
            self.assertEqual(response.status_code, 400)
            self.assertIn("message is required", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
