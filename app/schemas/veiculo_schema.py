
from typing import Optional, Literal
from pydantic import BaseModel, Field


class VeiculoEntrada(BaseModel):
    placa: str
    tipo: Literal["moto", "carro", "caminhao"]
    cor: str
    marca: str
    modelo: str
    observacoes: Optional[str] = None


class VeiculoSaida(BaseModel):
    # desconto em % (0 a 100), opcional
    desconto: float = Field(default=0, ge=0, le=100)
    valor_pago: float = Field(ge=0)
