"""Database initialization script run by the init container.

Creates tables and sets up the compliance agent's restricted DB role.
This module intentionally avoids importing from config.settings so it
can run in the lightweight init container without pydantic-settings.
"""

import asyncio
import logging
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

logger = logging.getLogger(__name__)

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@postgres:5432/healthoyster",
)


async def init_database() -> None:
    engine = create_async_engine(DATABASE_URL, echo=True)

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

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Tables created successfully")

    async with engine.begin() as conn:
        await conn.execute(
            text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'compliance') THEN
                        CREATE ROLE compliance WITH LOGIN PASSWORD 'compliance';
                    END IF;
                END
                $$;
            """)
        )

        await conn.execute(text("GRANT CONNECT ON DATABASE healthoyster TO compliance;"))

        await conn.execute(text("GRANT USAGE ON SCHEMA public TO compliance;"))

        await conn.execute(text("GRANT INSERT ON TABLE audit_logs TO compliance;"))

        await conn.execute(text("GRANT SELECT ON TABLE audit_logs TO compliance;"))

        await conn.execute(text("GRANT SELECT ON TABLE agent_configs TO compliance;"))

        logger.info("Compliance role configured (INSERT-only on audit_logs)")

    await engine.dispose()
    logger.info("Database initialization complete")


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    asyncio.run(init_database())


if __name__ == "__main__":
    main()
