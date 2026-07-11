
from pydantic import BaseModel, Field


class PrecoConfig(BaseModel):
    """Configuração dos preços por hora, por tipo de veículo."""
    preco_moto: float = Field(ge=0)
    preco_carro: float = Field(ge=0)
    preco_caminhao: float = Field(ge=0)
