"""Test: audit log tamper evidence.

Validates that content hashing and signatures work correctly,
and that tampered data is detectable.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api"))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from src.agent_runner.crypto import (
    content_hash,
    sign_message,
    verify_signature,
)


class TestContentHashing:
    def test_deterministic_hash(self):
        data = {"action": "test", "agent": "triage"}
        hash1 = content_hash(data)
        hash2 = content_hash(data)
        assert hash1 == hash2

    def test_different_data_different_hash(self):
        hash1 = content_hash({"action": "test1"})
        hash2 = content_hash({"action": "test2"})
        assert hash1 != hash2

    def test_key_order_independent(self):
        hash1 = content_hash({"b": 2, "a": 1})
        hash2 = content_hash({"a": 1, "b": 2})
        assert hash1 == hash2


class TestSignatureVerification:
    def setup_method(self):
        self.private_key = Ed25519PrivateKey.generate()
        self.public_key = self.private_key.public_key()

    def test_valid_signature_verifies(self):
        data = {"action": "test", "agent": "compliance"}
        signature = sign_message(self.private_key, data)
        assert verify_signature(self.public_key, data, signature)

    def test_tampered_data_fails_verification(self):
        data = {"action": "test", "agent": "compliance"}
        signature = sign_message(self.private_key, data)

        tampered = {"action": "test", "agent": "malicious"}
        assert not verify_signature(self.public_key, tampered, signature)

    def test_wrong_key_fails_verification(self):
        other_key = Ed25519PrivateKey.generate()
        data = {"action": "test"}
        signature = sign_message(self.private_key, data)
        assert not verify_signature(other_key.public_key(), data, signature)
