"""FastAPI application factory."""

from __future__ import annotations

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..db.session import _get_engine, _get_session_factory
from ..registry.service import list_active_agents_from_db, register_agent_in_memory
from .routes import (
    agents,
    audit,
    auth,
    health,
    mcp,
    pipelines,
    registry,
    settings,
    tasks,
    workspaces,
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    application = FastAPI(
        title="HealthOyster API",
        description="Compliance-native agent orchestration for healthcare",
        version="0.1.0",
        docs_url="/api/docs" if os.environ.get("ENVIRONMENT") != "production" else None,
        redoc_url=None,
    )

    _cors_origins = [
        o.strip()
        for o in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:3010,https://healthoyster.healthagents.cloud",
        ).split(",")
        if o.strip()
    ]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(tasks.router)
    application.include_router(agents.router)
    application.include_router(audit.router)
    application.include_router(registry.router)
    application.include_router(mcp.router)
    application.include_router(workspaces.router)
    application.include_router(pipelines.router)
    application.include_router(settings.router)

    @application.on_event("startup")
    async def on_startup():
        logging.basicConfig(
            level=os.environ.get("LOG_LEVEL", "INFO"),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        logger.info("HealthOyster API starting up")

        # Ensure all ORM tables exist (safe: create_all with checkfirst only adds missing tables)
        try:
            from ..models.agent_config import AgentConfig  # noqa: F401
            from ..models.allowed_email import AllowedEmail  # noqa: F401
            from ..models.audit_log import AuditLog  # noqa: F401
            from ..models.base import Base
            from ..models.mcp_caller import MCPCaller  # noqa: F401
            from ..models.pipeline import Pipeline  # noqa: F401
            from ..models.system_setting import SystemSetting  # noqa: F401
            from ..models.task_record import TaskRecord  # noqa: F401
            from ..models.user import User  # noqa: F401
            from ..models.workspace import Workspace  # noqa: F401
            from ..models.workspace_member import WorkspaceMember  # noqa: F401

            engine = _get_engine()
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all, checkfirst=True)
            logger.info("DB schema ensured (create_all checkfirst)")
        except Exception as e:
            logger.warning(f"Could not ensure DB schema on startup: {e}")

        try:
            async with _get_session_factory()() as session:
                db_agents = await list_active_agents_from_db(session)
                for agent in db_agents:
                    register_agent_in_memory(
                        agent.name,
                        {
                            "agent_card": agent.agent_card or {},
                            "policy": agent.policy or {},
                            "a2a_endpoint": agent.a2a_endpoint,
                            "public_key": agent.public_key,
                        },
                    )
                logger.info(f"Loaded {len(db_agents)} agents from DB into memory")
        except Exception as e:
            logger.warning(f"Could not pre-load agents from DB: {e}")

    return application


app = create_app()
