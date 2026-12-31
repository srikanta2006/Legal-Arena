from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional, Literal
from pydantic import Field, PositiveInt, model_validator
from urllib.parse import urlsplit


def provider_url(provider, url):
    if provider == "ollama":
        url = (url or "http://127.0.0.1:11434/v1").rstrip("/")
        parsed = urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
                or parsed.username is not None or parsed.query or parsed.fragment
                or parsed.path not in {"", "/v1"} or parsed.port == 0):
            raise ValueError("Ollama requires a local HTTP endpoint")
        return url if parsed.path else url + "/v1"
    expected = {"groq": "https://api.groq.com/openai/v1", "openai": "https://api.openai.com/v1"}[provider]
    if url and url.rstrip("/") != expected:
        raise ValueError("Remove the incompatible LLM_BASE_URL before using a cloud provider")
    return expected


class Settings(BaseSettings):
    PROJECT_NAME: str = "LegalArena API"
    ENVIRONMENT: Literal["development", "testing", "production"] = "development"
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    MAX_REQUEST_BYTES: PositiveInt = 524288
    RATE_LIMIT_ENABLED: bool = True
    MAX_CONCURRENT_TRIALS: PositiveInt = 1
    DAILY_MODEL_CALLS: int = Field(0, ge=0)
    MODEL_INTERVAL_SECONDS: int = Field(0, ge=0, le=60)
    CASE_TTL_HOURS: PositiveInt = 24
    MOOT_SESSION_TTL_HOURS: PositiveInt = 168
    TRIAL_TIMEOUT_SECONDS: PositiveInt = 1800
    PROVIDER_TIMEOUT_SECONDS: PositiveInt = 180
    PROVIDER_RETRIES: int = Field(1, ge=0, le=2)
    REGISTER_PER_MINUTE: PositiveInt = 10
    READ_PER_MINUTE: PositiveInt = 60
    TRIALS_PER_TEN_MINUTES: PositiveInt = 3
    MOVES_PER_MINUTE: PositiveInt = 10
    HELP_PER_MINUTE: PositiveInt = 5
    SEARCH_PER_MINUTE: PositiveInt = 30
    REPORTS_PER_MINUTE: PositiveInt = 30
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "info"
    OBSERVABILITY_ENABLED: bool = True
    OBSERVABILITY_DB: str = "./data/observability.sqlite3"
    OBSERVABILITY_RETENTION_DAYS: PositiveInt = 30
    OBSERVABILITY_QUEUE_SIZE: PositiveInt = 2000
    OBSERVABILITY_FLUSH_SECONDS: int = Field(2, ge=1, le=30)
    OBSERVABILITY_DASHBOARD_ENABLED: bool = False
    OBSERVABILITY_OPERATOR_TOKEN: Optional[str] = Field(None, repr=False, exclude=True)
    TOKEN_USAGE_TRACKING: bool = True
    
    LLM_PROVIDER: Literal["openai", "ollama", "groq"] = "openai"
    LLM_MODEL: str = "gpt-4o"
    GROQ_MODEL: Optional[str] = None
    OLLAMA_MODEL: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = Field(None, repr=False, exclude=True)
    GROQ_API_KEY: Optional[str] = Field(None, repr=False, exclude=True)
    LLM_BASE_URL: Optional[str] = Field(None, repr=False, exclude=True)

    EMBEDDING_PROVIDER: str = "chroma_default"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHROMADB_DIR: str = "./data/chromadb"
    MOOT_DB: str = "./data/moot.sqlite3"
    
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    RETRIEVER_TOP_K: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore", hide_input_in_errors=True
    )

    @property
    def origins(self):
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    @model_validator(mode="after")
    def validate_settings(self):
        production = self.ENVIRONMENT == "production"
        for origin in self.origins:
            parsed = urlsplit(origin)
            if (not parsed.hostname or "*" in origin or parsed.username is not None
                    or parsed.scheme not in ("http", "https") or parsed.port == 0
                    or origin != f"{parsed.scheme}://{parsed.netloc}"
                    or (production and parsed.scheme != "https")):
                raise ValueError("Set explicit frontend origins, HTTPS in production")
        if self.OBSERVABILITY_DASHBOARD_ENABLED and len(self.OBSERVABILITY_OPERATOR_TOKEN or "") < 32:
            raise ValueError("Set an operator token of at least 32 characters")
        provider_url(self.LLM_PROVIDER, self.LLM_BASE_URL)
        if production:
            if not self.RATE_LIMIT_ENABLED:
                raise ValueError("Production requires rate limits")
            for name in {self.LLM_PROVIDER, self.EMBEDDING_PROVIDER} & {"groq", "openai"}:
                key = getattr(self, name.upper() + "_API_KEY")
                if not key or not key.strip() or key.startswith("your_"):
                    raise ValueError("Missing production provider credentials")
        return self


settings = Settings()
