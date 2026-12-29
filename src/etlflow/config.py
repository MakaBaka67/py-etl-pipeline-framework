"""Environment-driven settings for etlflow."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings prefixed with ETLFLOW_."""

    model_config = SettingsConfigDict(
        env_prefix="ETLFLOW_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    state_db_path: str = Field(default=".etlflow_state.db")
    http_timeout_seconds: float = Field(default=30.0, gt=0.0)
    log_level: str = Field(default="INFO")
