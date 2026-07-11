from fastapi import HTTPException

from app.database.supabase_client import supabase


def criar_empresa(nome):
    response = (
        supabase
        .table("empresas")
        .insert({"nome": nome})
        .execute()
    )
    return response.data[0]


def remover_empresa(empresa_id):
    supabase.table("empresas").delete().eq("id", empresa_id).execute()


def buscar_empresa(empresa_id):
    response = (
        supabase
        .table("empresas")
        .select("*")
        .eq("id", empresa_id)
        .execute()
    )

    empresas = response.data

    if not empresas:
        raise HTTPException(status_code=404, detail="Empresa não encontrada.")

    return empresas[0]


def atualizar_config(empresa_id, preco_moto, preco_carro, preco_caminhao, quantidade_vagas):
    # garante que a empresa existe
    buscar_empresa(empresa_id)

    response = (
        supabase
        .table("empresas")
        .update({
            "preco_moto": preco_moto,
            "preco_carro": preco_carro,
            "preco_caminhao": preco_caminhao,
            "quantidade_vagas": quantidade_vagas,
        })
        .eq("id", empresa_id)
        .execute()
    )

    return response.data[0]
