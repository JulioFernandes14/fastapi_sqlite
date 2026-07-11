
from app.models import empresa_model
from app.views import usuario_view


def ver_config(empresa_id):
    empresa = empresa_model.buscar_empresa(empresa_id)
    dados = {
        "id": empresa["id"],
        "nome": empresa["nome"],
        "preco_moto": float(empresa["preco_moto"]),
        "preco_carro": float(empresa["preco_carro"]),
        "preco_caminhao": float(empresa["preco_caminhao"]),
    }
    return usuario_view.resposta_sucesso("Configuração da empresa", dados)


def configurar_precos(empresa_id, preco_moto, preco_carro, preco_caminhao):
    empresa = empresa_model.atualizar_precos(
        empresa_id, preco_moto, preco_carro, preco_caminhao
    )
    dados = {
        "id": empresa["id"],
        "nome": empresa["nome"],
        "preco_moto": float(empresa["preco_moto"]),
        "preco_carro": float(empresa["preco_carro"]),
        "preco_caminhao": float(empresa["preco_caminhao"]),
    }
    return usuario_view.resposta_sucesso("Preços atualizados com sucesso", dados)
