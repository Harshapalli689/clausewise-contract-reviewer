"""Create a PBKDF2 password hash for AUTH_USERS_JSON configuration."""
import argparse
import getpass
import sys

sys.path.insert(0, "backend")
from app.services.auth_service import hash_password, password_errors  # noqa: E402


parser = argparse.ArgumentParser(description="Create a ClauseWise PBKDF2 password hash")
parser.add_argument("--email", required=True)
parser.add_argument("--role", choices=["legal_admin", "legal_reviewer", "procurement"], required=True)
args = parser.parse_args()
password = getpass.getpass("Strong password: ")
errors = password_errors(password)
if errors:
    raise SystemExit("Password must contain: " + ", ".join(errors))
print('{"%s":{"role":"%s","password_hash":"%s"}}' % (args.email.lower(), args.role, hash_password(password)))
