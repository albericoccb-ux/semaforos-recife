"""Funções de texto usadas na importação e na busca."""
import re
import unicodedata


def limpar(valor) -> str:
    """Remove espaços repetidos, quebras de linha e espaços nas pontas."""
    return re.sub(r"\s+", " ", valor or "").strip()


def normalizar(valor) -> str:
    """MAIÚSCULAS e sem acentos, para busca (ex.: 'Antônio' -> 'ANTONIO')."""
    sem_acento = unicodedata.normalize("NFKD", limpar(valor))
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.upper()
