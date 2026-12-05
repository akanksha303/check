from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Autonomous Portfolio Management System"
    database_url: str = Field(default="sqlite:///./data/yubi_sim.db")
    simulation_seed: int = Field(default=42)
    default_client_count: int = Field(default=50)
    default_trading_days: int = Field(default=504)


settings = Settings()