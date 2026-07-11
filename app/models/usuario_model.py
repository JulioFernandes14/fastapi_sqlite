import bcrypt
import jwt
import os

from datetime import datetime, timedelta
from dotenv import load_dotenv
from fastapi import HTTPException

from app.database.supabase_client import supabase
from app.models import empresa_model

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
EXPIRATION_MINUTES = int(os.getenv("EXPIRATION_MINUTES", 60))

ALGORITHM = "HS256"


def listar_usuarios():
    response = supabase.table("usuarios").select("id, email, empresa_id").execute()
    return response.data


def buscar_usuario_por_email(email):
    response = (
        supabase
        .table("usuarios")
        .select("*")
        .eq("email", email)
        .execute()
    )

    usuarios = response.data

    return usuarios[0] if usuarios else None


def cadastrar_usuario(email, senha, nome_empresa):
    if buscar_usuario_por_email(email):
        raise HTTPException(
            status_code=400,
            detail="Já existe um usuário cadastrado com este email."
        )

    # 1) cria a empresa primeiro (o usuário é o dono dela)
    empresa = empresa_model.criar_empresa(nome_empresa)

    # 2) cria o usuário vinculado à empresa
    senha_hash = bcrypt.hashpw(
        senha.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    try:
        response = (
            supabase
            .table("usuarios")
            .insert({
                "email": email,
                "senha": senha_hash,
                "empresa_id": empresa["id"],
            })
            .execute()
        )
    except Exception:
        # se falhar ao criar o usuário, desfaz a empresa órfã
        empresa_model.remover_empresa(empresa["id"])
        raise HTTPException(
            status_code=400,
            detail="Não foi possível cadastrar o usuário."
        )

    usuario_criado = response.data[0]

    return {
        "mensagem": "Usuário e empresa cadastrados com sucesso.",
        "usuario": {
            "id": usuario_criado.get("id"),
            "email": usuario_criado.get("email"),
        },
        "empresa": {
            "id": empresa.get("id"),
            "nome": empresa.get("nome"),
        },
    }


def gerar_token(usuario_id, email, empresa_id):
    payload = {
        "sub": str(usuario_id),
        "email": email,
        "empresa_id": empresa_id,
        "exp": datetime.utcnow() + timedelta(minutes=EXPIRATION_MINUTES),
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token


def login_usuario(email, senha):
    usuario = buscar_usuario_por_email(email)

    if not usuario:
        raise HTTPException(status_code=401, detail="Email ou senha inválidos.")

    senha_hash = usuario.get("senha")

    if not bcrypt.checkpw(
        senha.encode("utf-8"),
        senha_hash.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail="Email ou senha inválidos.")

    token = gerar_token(
        usuario.get("id"),
        usuario.get("email"),
        usuario.get("empresa_id"),
    )

    return {
        "mensagem": "Login realizado com sucesso.",
        "token": token,
        "usuario": {
            "id": usuario.get("id"),
            "email": usuario.get("email"),
            "empresa_id": usuario.get("empresa_id"),
        },
    }
