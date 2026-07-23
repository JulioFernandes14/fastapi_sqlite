
from fastapi import FastAPI, Depends

from app.controllers import (
    usuario_controller,
    empresa_controller,
    veiculo_controller,
)
from app.schemas.usuario_schema import UsuarioCreate, Login
from app.schemas.empresa_schema import EmpresaConfig
from app.schemas.veiculo_schema import VeiculoEntrada, VeiculoSaida
from app.auth.auth import get_current_user

app = FastAPI(title="Gerenciador de Estacionamento Multiempresas")


@app.get("/")
def home():
    return {"msg": "API rodando"}


# ============================================================
#  AUTENTICAÇÃO / CONTA
# ============================================================
@app.post("/cadastro")
def cadastro(user: UsuarioCreate):
    # cria o usuário E a empresa dele de uma vez
    return usuario_controller.cadastrar(
        user.email,
        user.senha,
        user.nome_empresa,
    )


@app.post("/login")
def login(user: Login):
    return usuario_controller.login(user.email, user.senha)


@app.get("/usuarios")
def listar_usuarios(usuario: dict = Depends(get_current_user)):
    return usuario_controller.listar()


# ============================================================
#  EMPRESA (configuração dos preços por hora, por tipo)
# ============================================================
@app.get("/empresa/config")
def ver_config(usuario: dict = Depends(get_current_user)):
    return empresa_controller.ver_config(usuario["empresa_id"])


@app.put("/empresa/config")
def configurar_empresa(
    config: EmpresaConfig,
    usuario: dict = Depends(get_current_user),
):
    return empresa_controller.configurar(
        usuario["empresa_id"],
        config.preco_moto,
        config.preco_carro,
        config.preco_caminhao,
        config.quantidade_vagas,
    )


# ============================================================
#  VEÍCULOS / ESTACIONAMENTO
# ============================================================
@app.get("/dashboard")
def dashboard(usuario: dict = Depends(get_current_user)):
    return veiculo_controller.dashboard(usuario["empresa_id"])


@app.post("/veiculos/entrada")
def entrada_veiculo(
    dados: VeiculoEntrada,
    usuario: dict = Depends(get_current_user),
):
    return veiculo_controller.registrar_entrada(
        usuario["empresa_id"],
        dados.model_dump(),
    )


@app.get("/veiculos/estacionados")
def veiculos_estacionados(usuario: dict = Depends(get_current_user)):
    return veiculo_controller.listar_estacionados(usuario["empresa_id"])


@app.get("/veiculos/historico")
def historico_veiculos(usuario: dict = Depends(get_current_user)):
    return veiculo_controller.historico(usuario["empresa_id"])


@app.get("/veiculos/{veiculo_id}")
def detalhe_veiculo(
    veiculo_id: int,
    usuario: dict = Depends(get_current_user),
):
    return veiculo_controller.buscar(usuario["empresa_id"], veiculo_id)


@app.post("/veiculos/{veiculo_id}/saida")
def saida_veiculo(
    veiculo_id: int,
    dados: VeiculoSaida,
    usuario: dict = Depends(get_current_user),
):
    return veiculo_controller.registrar_saida(
        usuario["empresa_id"],
        veiculo_id,
        dados.desconto,
        dados.valor_pago,
    )
