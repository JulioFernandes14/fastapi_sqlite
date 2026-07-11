
from app.models import empresa_model, veiculo_model
from app.views import usuario_view


def _dados_empresa(empresa, empresa_id):
    ocupadas = veiculo_model.contar_estacionados(empresa_id)
    return {
        "id": empresa["id"],
        "nome": empresa["nome"],
        "preco_moto": float(empresa["preco_moto"]),
        "preco_carro": float(empresa["preco_carro"]),
        "preco_caminhao": float(empresa["preco_caminhao"]),
        "quantidade_vagas": empresa["quantidade_vagas"],
        "vagas_ocupadas": ocupadas,
        "vagas_disponiveis": empresa["quantidade_vagas"] - ocupadas,
    }


def ver_config(empresa_id):
    empresa = empresa_model.buscar_empresa(empresa_id)
    return usuario_view.resposta_sucesso("Configuração da empresa", _dados_empresa(empresa, empresa_id))


def configurar(empresa_id, preco_moto, preco_carro, preco_caminhao, quantidade_vagas):
    empresa = empresa_model.atualizar_config(
        empresa_id, preco_moto, preco_carro, preco_caminhao, quantidade_vagas
    )
    return usuario_view.resposta_sucesso("Configuração atualizada com sucesso", _dados_empresa(empresa, empresa_id))
