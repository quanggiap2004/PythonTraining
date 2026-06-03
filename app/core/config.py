from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/workspace"
    SECRET_KEY: str = "change-me-in-production"

    model_config = {"env_file": ".env"}


settings = Settings()
