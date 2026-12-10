from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    email: EmailStr
    password: str = Field(min_length=8)

    model_config = ConfigDict(extra="ignore")


class UserResponse(BaseModel):
    """Public user representation returned by API endpoints."""

    id: int
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    """Payload for logging in with email and password."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """JWT access token response returned upon authentication."""

    access_token: str
    token_type: str = "bearer"
