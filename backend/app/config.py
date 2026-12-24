import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    PORT = int(os.getenv("PORT", "5000"))
    SECRET_KEY = os.getenv("SECRET_KEY", "local-poc-secret")
    DATABASE_PATH = os.getenv("DATABASE_PATH", "instance/reviews.db")
    UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "15")) * 1024 * 1024
    MOCK_MODE = os.getenv("MOCK_MODE", "true").lower() == "true"
    RETRIEVAL_MODE = os.getenv("RETRIEVAL_MODE", "auto").lower()
    CHROMA_PATH = os.getenv("CHROMA_PATH", "instance/chroma")
    CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "legal_playbook")
    AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "false").lower() == "true"
    AUTH_USERS_JSON = os.getenv("AUTH_USERS_JSON", "{}")
