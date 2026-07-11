
from pydantic import BaseModel, Field


class EmpresaConfig(BaseModel):
    """Configuração da empresa: preços por hora (por tipo) e vagas."""
    preco_moto: float = Field(ge=0)
    preco_carro: float = Field(ge=0)
    preco_caminhao: float = Field(ge=0)
    quantidade_vagas: int = Field(ge=0)
