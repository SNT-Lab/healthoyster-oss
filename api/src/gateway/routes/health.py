import os

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session

router = APIRouter(prefix="/api/v1", tags=["health"])


@router.get("/health")
async def health_check(session: AsyncSession = Depends(get_session)):
    db_ok = False
    compliance_ok = False

    try:
        await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    try:
        compliance_url = os.environ.get(
            "COMPLIANCE_AGENT_BASE_URL", "http://compliance-agent:8002"
        )
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(f"{compliance_url}/health")
            compliance_ok = r.status_code == 200
    except Exception:
        pass

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": "healthoyster-api",
        "version": "0.1.0",
        "checks": {
            "database": "ok" if db_ok else "unreachable",
            "compliance_agent": "ok" if compliance_ok else "unreachable",
        },
    }
