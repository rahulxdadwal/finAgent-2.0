"""Application Settings and Configuration."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """FinAgent 2.0 Global Settings."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "FinAgent 2.0"
    VERSION: str = "2.0.0"
    API_PORT: int = 8000
    DEBUG: bool = False

    # LLM Settings
    LLM_PROVIDER: str = "mock"  # "gemini", "openai", "mock"
    GEMINI_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None
    LLM_MODEL_NAME: str = "gemini-2.5-flash"
    LLM_TEMPERATURE: float = 0.2

    # Financial & Quant Settings
    DEFAULT_RISK_FREE_RATE: float = 0.045  # 4.5% 10-yr Treasury yield
    MONTE_CARLO_SIMULATIONS: int = 1000
    MONTE_CARLO_DAYS: int = 60
    DEFAULT_CONFIDENCE_LEVEL: float = 0.95

    # SEC EDGAR Settings
    SEC_USER_AGENT: str = "FinAgentUniversityResearch student@finagent.edu"
    CACHE_DIR: Path = Path(".cache")
    CHROMA_PERSIST_DIR: Path = Path(".cache/chroma")
    MODELS_DIR: Path = Path("models")


settings = Settings()

# Ensure required cache and models directories exist
settings.CACHE_DIR.mkdir(parents=True, exist_ok=True)
settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)
