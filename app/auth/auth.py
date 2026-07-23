
import os
import jwt

from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
bearer_scheme = HTTPBearer(auto_error=False)


def verificar_token(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Token não enviado")

    token = credentials.credentials

    if len(token) < 10:
        raise HTTPException(status_code=401, detail="Token inválido")

    return token


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(bearer_scheme),
):
    """
    Decodifica o JWT e retorna os dados do usuário logado.
    É a dependência usada em todas as rotas do sistema para
    garantir o isolamento por empresa (multiempresa).
    """
    if credentials is None:
        raise HTTPException(status_code=401, detail="Token não enviado")

    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")

    empresa_id = payload.get("empresa_id")
    if empresa_id is None:
        raise HTTPException(status_code=401, detail="Token sem empresa vinculada")

    return {
        "usuario_id": payload.get("sub"),
        "email": payload.get("email"),
        "empresa_id": empresa_id,
    }
