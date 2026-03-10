from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Urban Flood Intelligence System"
    app_env: str = "dev"
    api_v1_prefix: str = "/api/v1"

    postgres_user: str = "gis"
    postgres_password: str = "gis"
    postgres_db: str = "urban_flood"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_sslmode: str | None = None

    default_rainfall_mm: float = 100.0
    hotspot_threshold: float = 75.0
    yamuna_level_m: float = 205.5
    yamuna_overflow_threshold_m: float = 205.0
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def database_url(self) -> str:
        base = (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
        if self.postgres_sslmode:
            return f"{base}?sslmode={self.postgres_sslmode}"
        return base

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
