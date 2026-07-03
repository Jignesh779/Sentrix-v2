"""Sentrix v2 — Encryption & hashing utilities.

Provides Fernet-based symmetric encryption for PII fields and SHA-256
hashing for deterministic look-ups (e-mail, document IDs, etc.).
"""

from __future__ import annotations

import hashlib
import logging
from functools import lru_cache
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings

logger = logging.getLogger("sentrix.encryption")


class EncryptionService:
    """Symmetric encryption (Fernet / AES-128-CBC) and SHA-256 hashing.

    Parameters
    ----------
    fernet_key:
        A URL-safe base-64 encoded 32-byte key.  When *None* a fresh
        key is generated automatically (useful for tests, **not** for
        production — the key would be lost on restart).
    """

    def __init__(self, fernet_key: Optional[str] = None) -> None:
        if fernet_key:
            self._key = fernet_key.encode()
        else:
            logger.warning(
                "No FERNET_KEY provided — generating an ephemeral key. "
                "Encrypted data will NOT survive a restart."
            )
            self._key = Fernet.generate_key()

        self._fernet = Fernet(self._key)
        logger.info("EncryptionService initialised")

    # ── Fernet encrypt / decrypt ─────────────────────────────────────

    def encrypt_pii(self, plaintext: str) -> str:
        """Encrypt *plaintext* and return a URL-safe base-64 ciphertext string.

        Uses Fernet (AES-128-CBC with HMAC-SHA256 authentication).
        """
        try:
            token = self._fernet.encrypt(plaintext.encode())
            return token.decode()
        except Exception:
            logger.exception("Encryption failed")
            raise

    def decrypt_pii(self, ciphertext: str) -> str:
        """Decrypt a Fernet *ciphertext* back to its original plaintext.

        Raises
        ------
        cryptography.fernet.InvalidToken
            If the ciphertext is invalid or has been tampered with.
        """
        try:
            plaintext = self._fernet.decrypt(ciphertext.encode())
            return plaintext.decode()
        except InvalidToken:
            logger.error("Decryption failed — invalid or tampered token")
            raise
        except Exception:
            logger.exception("Unexpected decryption error")
            raise

    # ── SHA-256 hashing ──────────────────────────────────────────────

    def hash_email(self, email: str) -> str:
        """Return a hex SHA-256 digest of a normalised e-mail address.

        The address is lowered and stripped before hashing so that
        ``" User@Example.COM "`` and ``"user@example.com"`` produce the
        same digest.
        """
        normalised = email.lower().strip()
        return hashlib.sha256(normalised.encode()).hexdigest()

    def hash_document_id(self, doc_id: str) -> str:
        """Return a hex SHA-256 digest of a document / passport ID."""
        return hashlib.sha256(doc_id.encode()).hexdigest()

    def hash_data(self, data: str) -> str:
        """Return a generic hex SHA-256 digest of *data*."""
        return hashlib.sha256(data.encode()).hexdigest()

    def verify_hash(self, data: str, expected_hash: str) -> bool:
        """Check whether the SHA-256 of *data* matches *expected_hash*.

        Returns
        -------
        bool
            ``True`` when the hashes match, ``False`` otherwise.
        """
        computed = hashlib.sha256(data.encode()).hexdigest()
        matches = computed == expected_hash
        if not matches:
            logger.debug("Hash verification failed for supplied data")
        return matches

    # ── Class helpers ────────────────────────────────────────────────

    @classmethod
    def generate_fernet_key(cls) -> str:
        """Generate and return a fresh Fernet key as a UTF-8 string.

        Run once to create a key, then store it in your ``.env``::

            python -c "from app.utils.encryption import EncryptionService; \\
                        print(EncryptionService.generate_fernet_key())"
        """
        key = Fernet.generate_key().decode()
        logger.info("New Fernet key generated (store it securely!)")
        return key


# ── Module-level accessor ────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_encryption_service() -> EncryptionService:
    """Return a cached :class:`EncryptionService` singleton.

    The Fernet key is pulled from application settings.  If
    ``FERNET_KEY`` is not configured an ephemeral key is used.
    """
    settings = get_settings()
    return EncryptionService(fernet_key=settings.FERNET_KEY)
