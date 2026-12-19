from math import asin, cos, radians, sin, sqrt
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Semaforo
from app.schemas import BairroOut, SemaforoOut, SemaforoProximoOut
from app.texto import normalizar

router = APIRouter(prefix="/semaforos", tags=["Semáforos"])


def _distancia_m(lat1, lon1, lat2, lon2) -> float:
    """Distância em metros entre dois pontos (fórmula de Haversine)."""
    r = 6371000
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * r * asin(sqrt(a))


@router.get("", response_model=List[SemaforoOut], summary="Listar e buscar semáforos")
def listar(
    q: Optional[str] = Query(None, description="Número do semáforo ou texto livre"),
    bairro: Optional[str] = Query(None, description="Nome do bairro. Ex.: 'Boa Viagem'"),
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    stmt = select(Semaforo).order_by(Semaforo.id)
    if bairro:
        stmt = stmt.where(Semaforo.bairro_busca == normalizar(bairro))
    if q and q.strip().isdigit():
        # Só números: é o número do semáforo ("001" vale 1).
        stmt = stmt.where(Semaforo.id == int(q.strip()))
    elif q:
        for palavra in normalizar(q).split():
            stmt = stmt.where(Semaforo.busca.contains(palavra, autoescape=True))
    return db.scalars(stmt.limit(limit).offset(offset)).all()


@router.get("/bairros", response_model=List[BairroOut], summary="Listar bairros")
def listar_bairros(db: Session = Depends(get_db)):
    linhas = db.execute(
        select(Semaforo.bairro, func.count(Semaforo.id))
        .group_by(Semaforo.bairro)
        .order_by(Semaforo.bairro)
    ).all()
    return [BairroOut(bairro=b, total=t) for b, t in linhas]


@router.get(
    "/proximos",
    response_model=List[SemaforoProximoOut],
    summary="Semáforos mais próximos de um ponto",
)
def proximos(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    raio_m: int = Query(1000, ge=50, le=20000, description="Raio de busca em metros"),
    limite: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    # São ~735 registros, então calcular em Python é rápido e simples.
    resultado = []
    for s in db.scalars(select(Semaforo)).all():
        d = _distancia_m(lat, lon, s.latitude, s.longitude)
        if d <= raio_m:
            dados = SemaforoOut.model_validate(s).model_dump()
            resultado.append(SemaforoProximoOut(**dados, distancia_m=round(d)))
    resultado.sort(key=lambda i: i.distancia_m)
    return resultado[:limite]


@router.get("/{semaforo_id}", response_model=SemaforoOut, summary="Obter um semáforo")
def obter(semaforo_id: int, db: Session = Depends(get_db)):
    semaforo = db.get(Semaforo, semaforo_id)
    if semaforo is None:
        raise HTTPException(status_code=404, detail="Semáforo não encontrado")
    return semaforo
