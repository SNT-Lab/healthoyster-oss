"""Identity verification for A2A messages.

Loads agent public keys and verifies Ed25519 signatures on messages.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ..agent_runner.crypto import load_public_key, verify_signature

logger = logging.getLogger(__name__)


class IdentityVerifier:
    def __init__(self, keys_dir: str = "/keys"):
        self.keys_dir = Path(keys_dir)
        self._public_keys: dict[str, Ed25519PublicKey] = {}

    def load_public_keys(self) -> int:
        """Load all agent public keys from the keys directory."""
        count = 0
        if not self.keys_dir.exists():
            logger.warning(f"Keys directory not found: {self.keys_dir}")
            return count

        for agent_dir in self.keys_dir.iterdir():
            if not agent_dir.is_dir():
                continue
            pub_key_path = agent_dir / "public.pem"
            if pub_key_path.exists():
                try:
                    self._public_keys[agent_dir.name] = load_public_key(str(pub_key_path))
                    count += 1
                except Exception as e:
                    logger.error(f"Failed to load public key for {agent_dir.name}: {e}")

        logger.info(f"Loaded {count} agent public keys")
        return count

    def register_public_key_pem(self, agent_name: str, pem: str) -> None:
        """Register a public key from PEM string (used during agent registration)."""
        from cryptography.hazmat.primitives.serialization import load_pem_public_key

        key = load_pem_public_key(pem.encode())
        if not isinstance(key, Ed25519PublicKey):
            raise TypeError(f"Expected Ed25519 public key for {agent_name}")
        self._public_keys[agent_name] = key

    def verify_agent_message(
        self,
        agent_name: str,
        data: dict[str, Any],
        signature_b64: str,
    ) -> bool:
        if agent_name not in self._public_keys:
            logger.warning(f"No public key registered for agent: {agent_name}")
            return False

        return verify_signature(self._public_keys[agent_name], data, signature_b64)

    def has_key(self, agent_name: str) -> bool:
        return agent_name in self._public_keys
