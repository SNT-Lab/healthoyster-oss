"""HIPAA middleware: detects potential PHI in request/response payloads."""

from __future__ import annotations

import logging
import re

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger(__name__)

SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CREDIT_CARD_PATTERN = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")


class HIPAAMiddleware(BaseHTTPMiddleware):
    """Middleware that warns when potential PHI patterns appear in requests."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method in ("POST", "PUT", "PATCH"):
            try:
                body = await request.body()
                body_text = body.decode("utf-8", errors="ignore")
                self._check_phi_patterns(body_text, request.url.path)
            except Exception:
                pass

        response = await call_next(request)
        return response

    def _check_phi_patterns(self, text: str, path: str) -> None:
        if SSN_PATTERN.search(text):
            logger.warning(f"Potential SSN detected in request to {path}")
        if CREDIT_CARD_PATTERN.search(text):
            logger.warning(f"Potential credit card number in request to {path}")
