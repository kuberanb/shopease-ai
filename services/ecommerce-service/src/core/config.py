"""Settings from environment variables or the .env file. Nothing else reads the environment."""

from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# An exact origin such as https://shop.example.com: no "*", no path, no "/" at the end.
Origin = Annotated[str, Field(pattern=r"^https?://[^/*\s]+$")]


class Limit(BaseModel):
    """At most `times` requests in each window of `seconds`."""

    times: PositiveInt
    seconds: PositiveInt


class RateLimits(BaseModel):
    """Each name says what is limited and who is counted."""

    general_ip: Limit = Limit(times=300, seconds=60)
    login_ip: Limit = Limit(times=20, seconds=60)
    login_email: Limit = Limit(times=10, seconds=15 * 60)
    register_ip: Limit = Limit(times=20, seconds=60 * 60)
    refresh_ip: Limit = Limit(times=60, seconds=60)
    change_password_user: Limit = Limit(times=5, seconds=15 * 60)
    checkout_user: Limit = Limit(times=10, seconds=60)
    image_upload_user: Limit = Limit(times=30, seconds=60)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        # Otherwise a startup error prints the refused value, such as a short JWT_SECRET.
        hide_input_in_errors=True,
    )

    # Required. The app refuses to start without them.
    environment: Literal["development", "test", "production"]
    database_url: SecretStr
    redis_url: SecretStr
    jwt_secret: SecretStr = Field(min_length=32)
    cors_origins: list[Origin]
    cookie_secure: bool
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    shipping_fee: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    media_root: Path
    media_base_url: str

    # Optional.
    database_pool_size: PositiveInt = 10
    access_token_minutes: PositiveInt = 15
    refresh_token_days: PositiveInt = 7
    session_days: PositiveInt = 30
    refresh_retry_seconds: NonNegativeInt = 10
    body_max_bytes: PositiveInt = 1024 * 1024
    image_max_bytes: PositiveInt = 5 * 1024 * 1024
    image_max_pixels: PositiveInt = 25_000_000
    image_max_side: PositiveInt = 1600
    images_per_product: PositiveInt = 8
    rate_limits: RateLimits = RateLimits()

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def check_production(self) -> Self:
        https_only = all(origin.startswith("https://") for origin in self.cors_origins)
        if self.is_production and not (self.cookie_secure and https_only):
            raise ValueError("Production needs COOKIE_SECURE=true and https:// in CORS_ORIGINS")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
