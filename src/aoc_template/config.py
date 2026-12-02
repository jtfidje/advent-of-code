from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    aoc_session: str = ""
    aoc_user_agent: str = "aoc_template (personal puzzle workspace setup script)"
    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env")

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT


settings = Settings()
