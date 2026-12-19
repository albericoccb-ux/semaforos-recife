"""
Importa a planilha de semáforos (CSV) para o PostgreSQL.

Uso (dentro da pasta backend, com o ambiente virtual ativo):
    python -m scripts.importar_planilha dados/semaforos.csv

Pode ser executado quantas vezes quiser: a tabela é recriada com os dados
atuais da planilha. Nada é apagado da planilha; ela continua sendo a fonte.
Gera o arquivo relatorio_importacao.txt com tudo que foi ajustado.
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

from sqlalchemy.orm import Session

from app.database import Base, engine
from app.models import Semaforo
from app.texto import limpar, normalizar

# Retângulo aproximado que contém o Recife (para detectar coordenadas erradas).
LAT_MIN, LAT_MAX = -8.25, -7.85
LON_MIN, LON_MAX = -35.10, -34.80


def dentro_do_recife(lat, lon) -> bool:
    return LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX


def ler_coordenadas(texto):
    """Retorna (lat, lon, aviso). Se não der para ler, lat/lon vêm None."""
    bruto = texto
    s = re.sub(r"\s+", "", texto or "")      # tira espaços e quebras de linha
    s = re.sub(r",{2,}", ",", s)            # vírgula dupla -> uma só
    partes = s.split(",")
    if len(partes) != 2:
        return None, None, f"formato ilegível: {bruto!r}"
    try:
        lat, lon = float(partes[0]), float(partes[1])
    except ValueError:
        return None, None, f"valor não numérico: {bruto!r}"

    aviso = None
    if s != bruto.replace(" ", ""):
        aviso = f"texto da coordenada limpo ({bruto!r} -> {s!r})"

    if not dentro_do_recife(lat, lon):
        # Erro comum: ponto decimal no lugar errado (ex.: -348.7 em vez de -34.87)
        for lat2, lon2 in ((lat, lon / 10), (lat / 10, lon)):
            if dentro_do_recife(lat2, lon2):
                return lat2, lon2, (
                    f"CONFIRMAR NO MAPA: coordenada fora do Recife ({lat}, {lon}) "
                    f"ajustada para ({lat2}, {lon2})"
                )
        return None, None, f"coordenada fora do Recife e sem correção: ({lat}, {lon})"
    return lat, lon, aviso


def main(caminho_csv: str):
    linhas = list(csv.DictReader(open(caminho_csv, encoding="utf-8-sig", newline="")))
    registros, avisos, erros = [], [], []

    for linha in linhas:
        num = int(limpar(linha["Sem. Nº"]))
        lat, lon, aviso = ler_coordenadas(linha["GEOLOCALIZAÇÃO"])
        if aviso:
            (avisos if lat is not None else erros).append(f"Nº {num}: {aviso}")
        if lat is None:
            continue  # sem coordenada não dá para traçar rota

        l1, l2 = limpar(linha["Localização 1"]), limpar(linha["Localização 2"])
        l3, l4 = limpar(linha["Localização 3"]), limpar(linha["Localização 4"])
        bairro = limpar(linha["Bairro"])
        descricao = limpar(linha["LOCAL CONCATENADO"]) or f"{l1} / {l2}"
        rede = limpar(linha["REDE"])
        registros.append(
            Semaforo(
                id=num,
                localizacao_1=l1,
                localizacao_2=l2,
                localizacao_3=l3 or None,
                localizacao_4=l4 or None,
                bairro=bairro,
                descricao=descricao,
                latitude=lat,
                longitude=lon,
                empresa=limpar(linha["EMPRESA"]),
                rede=rede or None,
                bairro_busca=normalizar(bairro),
                busca=normalizar(" ".join([descricao, l3, l4, bairro])),
            )
        )

    # Pontos de atenção (nada é alterado, só reportado)
    por_desc, por_geo = defaultdict(list), defaultdict(list)
    for r in registros:
        por_desc[r.descricao].append(r.id)
        por_geo[(r.latitude, r.longitude)].append(r.id)
    desc_repetidas = {k: v for k, v in por_desc.items() if len(v) > 1}
    geo_repetidas = {k: v for k, v in por_geo.items() if len(v) > 1}
    sem_rede = [r.id for r in registros if not r.rede]

    # Grava no banco: recria a tabela e insere tudo numa única transação.
    Base.metadata.drop_all(engine, tables=[Semaforo.__table__])
    Base.metadata.create_all(engine, tables=[Semaforo.__table__])
    with Session(engine) as sessao:
        sessao.add_all(registros)
        sessao.commit()

    rel = [
        "RELATÓRIO DE IMPORTAÇÃO",
        f"Linhas lidas na planilha: {len(linhas)}",
        f"Semáforos importados:     {len(registros)}",
        f"Não importados (sem coordenada válida): {len(erros)}",
        "",
        f"AJUSTES AUTOMÁTICOS NAS COORDENADAS ({len(avisos)}):",
        *(f"  - {a}" for a in avisos),
        "",
        f"NÃO IMPORTADOS ({len(erros)}):",
        *(f"  - {e}" for e in erros),
        "",
        f"DESCRIÇÕES REPETIDAS, REVISAR NA PLANILHA ({len(desc_repetidas)}):",
        *(f"  - Nºs {v}: {k}" for k, v in desc_repetidas.items()),
        "",
        f"COORDENADAS IDÊNTICAS EM SEMÁFOROS DIFERENTES ({len(geo_repetidas)}):",
        *(f"  - Nºs {v}: {k}" for k, v in geo_repetidas.items()),
        "",
        f"SEM 'REDE' PREENCHIDA ({len(sem_rede)}): Nºs {sem_rede}",
    ]
    texto = "\n".join(rel)
    Path("relatorio_importacao.txt").write_text(texto, encoding="utf-8")
    print(texto)
    print("\nRelatório salvo em relatorio_importacao.txt")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dados/semaforos.csv")
