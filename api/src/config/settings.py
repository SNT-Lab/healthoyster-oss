from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    environment: str = Field(default="local", description="Runtime environment")
    log_level: str = Field(default="INFO", description="Logging level")

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@postgres:5432/healthoyster",
    )
    redis_url: str = Field(default="redis://:redissecret@redis:6379")

    google_client_id: str = Field(default="")
    google_client_secret: str = Field(default="")

    gemini_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")
    anthropic_api_key: str = Field(default="")

    jwt_secret: str = Field(default="dev-jwt-secret-change-in-production")
    jwt_algorithm: str = Field(default="HS256")
    jwt_expiration_minutes: int = Field(default=1440)

    otel_exporter_otlp_endpoint: str = Field(default="http://otel-collector:4317")
    otel_service_name: str = Field(default="healthoyster-api")

    agent_runner_base_url: str = Field(default="http://agent-runner:8001")
    compliance_agent_base_url: str = Field(default="http://compliance-agent:8002")

    keys_dir: str = Field(default="/keys")
    agents_dir: str = Field(default="/agents")
    policies_dir: str = Field(default="/policies")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
