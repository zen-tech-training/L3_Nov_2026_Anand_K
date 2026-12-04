from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    AI_COORDINATOR_URL: str = "http://localhost:9000"

    REQUEST_TIMEOUT: int = 120

    model_config = SettingsConfigDict(
        env_file=".env"
    )


settings = Settings()