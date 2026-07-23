
from app.models import veiculo_model
from app.views import usuario_view


def registrar_entrada(empresa_id, dados):
    veiculo = veiculo_model.registrar_entrada(empresa_id, dados)
    return usuario_view.resposta_sucesso("Entrada registrada com sucesso", veiculo)


def listar_estacionados(empresa_id):
    veiculos = veiculo_model.listar_estacionados(empresa_id)
    return usuario_view.resposta_sucesso("Veículos estacionados", veiculos)


def buscar(empresa_id, veiculo_id):
    veiculo = veiculo_model.buscar_veiculo(empresa_id, veiculo_id)
    return usuario_view.resposta_sucesso("Detalhes do veículo", veiculo)


def registrar_saida(empresa_id, veiculo_id, desconto, valor_pago):
    veiculo = veiculo_model.registrar_saida(
        empresa_id, veiculo_id, desconto, valor_pago
    )
    return usuario_view.resposta_sucesso("Saída registrada com sucesso", veiculo)


def historico(empresa_id):
    veiculos = veiculo_model.historico(empresa_id)
    return usuario_view.resposta_sucesso("Histórico de veículos", veiculos)


def dashboard(empresa_id):
    dados = veiculo_model.dashboard(empresa_id)
    return usuario_view.resposta_sucesso("Dashboard do dia", dados)
