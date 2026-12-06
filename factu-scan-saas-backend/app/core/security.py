import hashlib
import secrets

from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()
# Verify nonexistent accounts against a real hash to reduce timing disclosure.
_dummy_hash = password_hasher.hash(secrets.token_urlsafe(32))


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    return password_hasher.verify(password, hashed or _dummy_hash) and hashed is not None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
