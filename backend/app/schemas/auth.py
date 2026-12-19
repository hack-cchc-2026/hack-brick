from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.security import UserRole


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    nombre: str
    rol: UserRole


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UserSummary
