
from pydantic import BaseModel


class UsuarioCreate(BaseModel):
    email: str
    senha: str
    nome_empresa: str


class Login(BaseModel):
    email: str
    senha: str
