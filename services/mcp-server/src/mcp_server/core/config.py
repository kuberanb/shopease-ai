from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    ecommerce_api_url: str = "http://127.0.0.1:8000"
    request_timeout: float = 10.0

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()