from typing import Optional

from pydantic import BaseModel, ConfigDict


class SemaforoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    localizacao_1: str
    localizacao_2: str
    localizacao_3: Optional[str] = None
    localizacao_4: Optional[str] = None
    bairro: str
    descricao: str
    latitude: float
    longitude: float
    empresa: str
    rede: Optional[str] = None


class SemaforoProximoOut(SemaforoOut):
    distancia_m: int


class BairroOut(BaseModel):
    bairro: str
    total: int
