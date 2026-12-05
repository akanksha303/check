from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SQLITE_URL = "sqlite:///./data/yubi_sim.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Autonomous Portfolio Management System"
    database_url: str = Field(default=DEFAULT_SQLITE_URL)
    simulation_seed: int = Field(default=42)
    default_client_count: int = Field(default=50)
    default_trading_days: int = Field(default=504)

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str | None) -> str:
        if value is None or not str(value).strip():
            return DEFAULT_SQLITE_URL
        cleaned = str(value).strip()
        if cleaned.startswith("postgres://"):
            cleaned = "postgresql+psycopg2://" + cleaned[len("postgres://") :]
        elif cleaned.startswith("postgresql://"):
            cleaned = "postgresql+psycopg2://" + cleaned[len("postgresql://") :]
        return cleaned


settings = Settings()
