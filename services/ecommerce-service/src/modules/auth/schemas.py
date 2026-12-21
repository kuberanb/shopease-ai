from pydantic import BaseModel, Field

from src.core.schemas import AdminPassword, Email, Name, NewPassword, Phone, RequestModel


class RegisterRequest(RequestModel):
    email: Email
    password: NewPassword
    full_name: Name
    phone: Phone | None = None


class NewAdmin(RegisterRequest):
    """Used only by scripts/create_admin.py."""

    password: AdminPassword


class LoginRequest(RequestModel):
    email: Email
    password: str = Field(min_length=1, max_length=128)


class AccessToken(BaseModel):
    """The refresh token is not here. It is sent in a cookie that scripts cannot read."""

    access_token: str
    expires_in: int = Field(description="Seconds until the access token expires")
