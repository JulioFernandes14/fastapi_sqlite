
import os
import jwt

from fastapi import Header, HTTPException
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"


def verificar_token(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token não enviado")

    token = authorization.replace("Bearer ", "")

    if len(token) < 10:
        raise HTTPException(status_code=401, detail="Token inválido")

    return token


def get_current_user(authorization: str = Header(None)):
    """
    Decodifica o JWT e retorna os dados do usuário logado.
    É a dependência usada em todas as rotas do sistema para
    garantir o isolamento por empresa (multiempresa).
    """
    if not authorization:
        raise HTTPException(status_code=401, detail="Token não enviado")

    token = authorization.replace("Bearer ", "")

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
