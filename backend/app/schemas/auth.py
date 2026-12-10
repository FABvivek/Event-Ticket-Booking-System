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
