from pydantic import BaseModel, EmailStr


class CrearUsuarioRequest(BaseModel):
    username: str
    password: str
    role: str = "auditor"
    email: str | None = None


class UsuarioResponse(BaseModel):
    username: str
    email: str | None = None
    role: str
    is_active: bool

class UsersListResponse(BaseModel):
    total: int
    items: list[UsuarioResponse]