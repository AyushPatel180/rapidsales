"""Application configuration."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # API Keys
    OPENAI_API_KEY: str
    
    # LLM Model Configuration
    WHATSAPP_MODEL: str = "gpt-4.1-nano"
    EMAIL_MODEL: str = "gpt-4.1-mini"
    VOICE_MODEL: str = "gpt-4.1-mini"
    
    # Infrastructure
    REDIS_URL: str = "redis://localhost:6379/0"
    SQLITE_DB_PATH: str = "./stats.db"
    
    # Observability
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST: str = "http://localhost:3000"
    
    # Cache Settings
    L1_CACHE_SIZE: int = 1000
    EMAIL_SEMANTIC_THRESHOLD: float = 0.92
    WHATSAPP_CACHE_TTL: int = 3600
    EMAIL_CACHE_TTL: int = 86400
    VOICE_CACHE_TTL: int = 604800
    
    # Logging
    LOG_LEVEL: str = "INFO"


settings = Settings()
