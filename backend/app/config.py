from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "LegalArena API"
    ENVIRONMENT: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "info"
    
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o"
    GROQ_MODEL: Optional[str] = None
    OLLAMA_MODEL: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    LLM_BASE_URL: Optional[str] = None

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
        extra="ignore"
    )

settings = Settings()
