from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "AI Benchmark Suite"
    APP_VERSION: str = "1.0.0"

    DATABASE_URL: str = "postgresql+asyncpg://benchmark:benchmark@localhost:5432/ai_benchmark"
    SYNC_DATABASE_URL: str = "postgresql://benchmark:benchmark@localhost:5432/ai_benchmark"

    REDIS_URL: str = "redis://localhost:6379/0"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    ENCRYPTION_KEY: str = "change-this-to-a-secure-key-in-production"

    MAX_CONCURRENT_BENCHMARKS: int = 5
    DEFAULT_TIMEOUT: int = 300
    MAX_RETRIES: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
