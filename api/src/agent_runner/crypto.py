"""Ed25519 signing and verification for A2A message integrity."""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_pem_private_key,
    load_pem_public_key,
)

logger = logging.getLogger(__name__)


def load_private_key(path: str | Path) -> Ed25519PrivateKey:
    with open(path, "rb") as f:
        key = load_pem_private_key(f.read(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise TypeError(f"Expected Ed25519 private key, got {type(key)}")
    return key


def load_public_key(path: str | Path) -> Ed25519PublicKey:
    with open(path, "rb") as f:
        key = load_pem_public_key(f.read())
    if not isinstance(key, Ed25519PublicKey):
        raise TypeError(f"Expected Ed25519 public key, got {type(key)}")
    return key


def get_public_key_pem(private_key: Ed25519PrivateKey) -> str:
    pub = private_key.public_key()
    return pub.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()


def content_hash(data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()


def sign_message(private_key: Ed25519PrivateKey, data: dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, default=str)
    signature = private_key.sign(canonical.encode())
    import base64

    return base64.b64encode(signature).decode()


def verify_signature(
    public_key: Ed25519PublicKey, data: dict[str, Any], signature_b64: str
) -> bool:
    import base64

    try:
        canonical = json.dumps(data, sort_keys=True, default=str)
        signature = base64.b64decode(signature_b64)
        public_key.verify(signature, canonical.encode())
        return True
    except Exception:
        logger.warning("Signature verification failed")
        return False
