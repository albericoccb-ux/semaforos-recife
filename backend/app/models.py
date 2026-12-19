from typing import Optional

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Semaforo(Base):
    __tablename__ = "semaforos"

    # O id é o próprio "Sem. Nº" da planilha.
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    localizacao_1: Mapped[str] = mapped_column(String(200))
    localizacao_2: Mapped[str] = mapped_column(String(200))
    localizacao_3: Mapped[Optional[str]] = mapped_column(String(200))
    localizacao_4: Mapped[Optional[str]] = mapped_column(String(200))
    bairro: Mapped[str] = mapped_column(String(100))
    descricao: Mapped[str] = mapped_column(String(400))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    empresa: Mapped[str] = mapped_column(String(50))
    rede: Mapped[Optional[str]] = mapped_column(String(150))

    # Colunas auxiliares só para busca (maiúsculas, sem acento).
    bairro_busca: Mapped[str] = mapped_column(String(100), index=True)
    busca: Mapped[str] = mapped_column(Text)
