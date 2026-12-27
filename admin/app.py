"""Administração dos semáforos (uso local).

Rodar, dentro da pasta admin e com o ambiente virtual do admin ativo:
    streamlit run app.py
"""
import csv
import io
import os
import re
import unicodedata
from datetime import date
from typing import Optional
from urllib.parse import urlparse

import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

# Retângulo aproximado do Recife, para barrar coordenadas digitadas errado.
LAT_MIN, LAT_MAX = -8.25, -7.85
LON_MIN, LON_MAX = -35.10, -34.80

st.set_page_config(page_title="Admin • Semáforos Recife", page_icon="🚦", layout="centered")


# ----------------------------------------------------------------- utilidades
def limpar(valor) -> str:
    return re.sub(r"\s+", " ", valor or "").strip()


def normalizar(valor) -> str:
    sem_acento = unicodedata.normalize("NFKD", limpar(valor))
    return "".join(c for c in sem_acento if not unicodedata.combining(c)).upper()


def ler_coordenadas(texto: str):
    """Aceita 'lat, lon' (o formato que o Google Maps copia)."""
    s = re.sub(r"\s+", "", texto or "").replace(";", ",")
    partes = s.split(",")
    if len(partes) != 2:
        raise ValueError("Coordenadas: use o formato  latitude, longitude")
    try:
        lat, lon = float(partes[0]), float(partes[1])
    except ValueError:
        raise ValueError("Coordenadas: use números com ponto decimal, ex.: -8.0628, -34.8808")
    if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
        raise ValueError("Coordenadas fora da região do Recife. Confira o sinal e o ponto decimal.")
    return lat, lon


# ---------------------------------------------------------------------- banco
@st.cache_resource
def get_engine():
    url = os.getenv("DATABASE_URL")
    if not url:
        return None
    return create_engine(url, pool_pre_ping=True)


engine = get_engine()
if engine is None:
    st.error("DATABASE_URL não encontrada. Crie o arquivo admin/.env (veja .env.example).")
    st.stop()

host_banco = urlparse(os.getenv("DATABASE_URL", "")).hostname or "?"


def buscar(termo: str, limite: int = 100):
    termo = termo.strip()
    sql, params = "SELECT id, descricao, bairro FROM semaforos", {"lim": limite}
    if termo.isdigit():
        sql += " WHERE id = :id"
        params["id"] = int(termo)
    elif termo:
        condicoes = []
        for i, palavra in enumerate(normalizar(termo).split()):
            esc = palavra.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            condicoes.append(f"busca LIKE :p{i} ESCAPE '\\'")
            params[f"p{i}"] = f"%{esc}%"
        sql += " WHERE " + " AND ".join(condicoes)
    sql += " ORDER BY id LIMIT :lim"
    with engine.connect() as con:
        return con.execute(text(sql), params).mappings().all()


def obter(semaforo_id: int):
    with engine.connect() as con:
        return con.execute(
            text("SELECT * FROM semaforos WHERE id = :id"), {"id": semaforo_id}
        ).mappings().first()


def proximo_id() -> int:
    with engine.connect() as con:
        return (con.execute(text("SELECT COALESCE(MAX(id), 0) FROM semaforos")).scalar() or 0) + 1


def empresas_existentes():
    with engine.connect() as con:
        linhas = con.execute(text("SELECT DISTINCT empresa FROM semaforos ORDER BY empresa")).all()
    return [l[0] for l in linhas]


def montar_registro(semaforo_id, f) -> dict:
    """Valida o formulário e devolve o registro pronto para gravar."""
    l1, l2 = limpar(f["l1"]).upper(), limpar(f["l2"]).upper()
    l3, l4 = limpar(f["l3"]).upper(), limpar(f["l4"]).upper()
    bairro, empresa = limpar(f["bairro"]).upper(), limpar(f["empresa"]).upper()
    rede = limpar(f["rede"]).upper()
    descricao = limpar(f["descricao"]).upper() or f"{l1} / {l2}"
    faltando = [n for n, v in [("Localização 1", l1), ("Localização 2", l2),
                               ("Bairro", bairro), ("Empresa", empresa)] if not v]
    if faltando:
        raise ValueError("Preencha: " + ", ".join(faltando))
    lat, lon = ler_coordenadas(f["coords"])
    return {
        "id": semaforo_id, "l1": l1, "l2": l2, "l3": l3 or None, "l4": l4 or None,
        "bairro": bairro, "descricao": descricao, "lat": lat, "lon": lon,
        "empresa": empresa, "rede": rede or None,
        "bairro_busca": normalizar(bairro),
        "busca": normalizar(" ".join([descricao, l3, l4, bairro])),
    }


def gravar(reg: dict, novo: bool):
    if novo:
        sql = """INSERT INTO semaforos (id, localizacao_1, localizacao_2, localizacao_3,
                 localizacao_4, bairro, descricao, latitude, longitude, empresa, rede,
                 bairro_busca, busca)
                 VALUES (:id, :l1, :l2, :l3, :l4, :bairro, :descricao, :lat, :lon,
                 :empresa, :rede, :bairro_busca, :busca)"""
    else:
        sql = """UPDATE semaforos SET localizacao_1=:l1, localizacao_2=:l2,
                 localizacao_3=:l3, localizacao_4=:l4, bairro=:bairro, descricao=:descricao,
                 latitude=:lat, longitude=:lon, empresa=:empresa, rede=:rede,
                 bairro_busca=:bairro_busca, busca=:busca WHERE id=:id"""
    with engine.begin() as con:
        con.execute(text(sql), reg)


def excluir(semaforo_id: int):
    with engine.begin() as con:
        con.execute(text("DELETE FROM semaforos WHERE id = :id"), {"id": semaforo_id})


CABECALHO = ["Sem. Nº", "Localização 1", "Localização 2", "Localização 3", "Localização 4",
             "Bairro", "LOCAL CONCATENADO", "GEOLOCALIZAÇÃO", "EMPRESA", "REDE"]


def linhas_para_exportar():
    """Todos os semáforos, nas mesmas colunas da planilha original."""
    with engine.connect() as con:
        registros = con.execute(text(
            "SELECT id, localizacao_1, localizacao_2, localizacao_3, localizacao_4, bairro, "
            "descricao, latitude, longitude, empresa, rede FROM semaforos ORDER BY id"
        )).all()
    return [
        [r[0], r[1], r[2], r[3] or "", r[4] or "", r[5], r[6], f"{r[7]}, {r[8]}", r[9], r[10] or ""]
        for r in registros
    ]


def gerar_xlsx(linhas) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Semáforos"
    ws.append(CABECALHO)
    for celula in ws[1]:
        celula.font = Font(bold=True)
    for linha in linhas:
        ws.append(linha)
    ws.freeze_panes = "A2"
    for coluna, largura in zip("ABCDEFGHIJ", [9, 32, 32, 28, 20, 22, 48, 24, 14, 26]):
        ws.column_dimensions[coluna].width = largura
    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def gerar_csv(linhas) -> bytes:
    saida = io.StringIO()
    escritor = csv.writer(saida)
    escritor.writerow(CABECALHO)
    escritor.writerows(linhas)
    return saida.getvalue().encode("utf-8-sig")  # abre certo no Excel, com acentos


def aviso(tipo: str, mensagem: str):
    """Guarda uma mensagem para aparecer depois do próximo recarregamento."""
    st.session_state["aviso"] = (tipo, mensagem)


def campos(atual: Optional[dict], chave: str, empresas) -> dict:
    """Desenha os campos do formulário e devolve o que foi digitado."""
    a = atual or {}
    coords = f"{a['latitude']}, {a['longitude']}" if a else ""
    f = {}
    f["l1"] = st.text_input("Localização 1 *", a.get("localizacao_1", ""), key=f"l1_{chave}")
    f["l2"] = st.text_input("Localização 2 *", a.get("localizacao_2", ""), key=f"l2_{chave}")
    c1, c2 = st.columns(2)
    f["l3"] = c1.text_input("Localização 3", a.get("localizacao_3") or "", key=f"l3_{chave}")
    f["l4"] = c2.text_input("Localização 4", a.get("localizacao_4") or "", key=f"l4_{chave}")
    f["bairro"] = st.text_input("Bairro *", a.get("bairro", ""), key=f"bairro_{chave}")
    f["descricao"] = st.text_input(
        "Descrição (aparece no app)", a.get("descricao", ""), key=f"desc_{chave}",
        help="Deixe em branco para gerar automaticamente: Localização 1 / Localização 2.",
    )
    f["coords"] = st.text_input(
        "Coordenadas (latitude, longitude) *", coords, key=f"coords_{chave}",
        help="No Google Maps, clique com o botão direito no ponto e clique nos números para copiar.",
    )
    c3, c4 = st.columns(2)
    f["empresa"] = c3.text_input("Empresa *", a.get("empresa", ""), key=f"emp_{chave}")
    f["rede"] = c4.text_input("Rede", a.get("rede") or "", key=f"rede_{chave}")
    c3.caption("Existentes: " + ", ".join(empresas))
    return f


# ------------------------------------------------------------------- interface
st.title("🚦 Administração de Semáforos")
st.caption(f"Banco conectado: **{host_banco}** — as alterações valem na hora para o app.")

if "aviso" in st.session_state:
    tipo, msg = st.session_state.pop("aviso")
    (st.success if tipo == "ok" else st.error)(msg)

empresas = empresas_existentes()
aba_editar, aba_novo, aba_exportar = st.tabs(["Buscar e editar", "Novo semáforo", "Exportar"])

with aba_editar:
    termo = st.text_input("Buscar por número, rua, avenida ou bairro", key="termo")
    resultados = buscar(termo)
    if not resultados:
        st.info("Nenhum semáforo encontrado.")
    else:
        ids = [r["id"] for r in resultados]
        rotulo = {r["id"]: f"{r['id']} — {r['descricao']} ({r['bairro']})" for r in resultados}
        escolhido = st.selectbox(
            f"Resultados ({len(ids)}{'+' if len(ids) >= 100 else ''})",
            ids, format_func=lambda i: rotulo[i],
        )
        atual = obter(escolhido)
        st.subheader(f"Semáforo nº {escolhido}")
        with st.form(f"editar_{escolhido}"):
            dados = campos(dict(atual), f"e{escolhido}", empresas)
            salvar = st.form_submit_button("Salvar alterações", type="primary")
        if salvar:
            try:
                gravar(montar_registro(escolhido, dados), novo=False)
                aviso("ok", f"Semáforo nº {escolhido} atualizado.")
                st.rerun()
            except ValueError as e:
                st.error(str(e))

        with st.expander("Excluir este semáforo"):
            confirma = st.checkbox(
                f"Confirmo que quero excluir o semáforo nº {escolhido} (não tem volta)",
                key=f"conf_{escolhido}",
            )
            if st.button("Excluir definitivamente", disabled=not confirma):
                excluir(escolhido)
                aviso("ok", f"Semáforo nº {escolhido} excluído.")
                st.rerun()

with aba_novo:
    st.subheader("Cadastrar semáforo")
    with st.form("novo"):
        novo_id = st.number_input("Número do semáforo *", min_value=1, value=proximo_id(), step=1)
        dados_novo = campos(None, "novo", empresas)
        criar = st.form_submit_button("Cadastrar", type="primary")
    if criar:
        try:
            if obter(int(novo_id)):
                raise ValueError(f"Já existe o semáforo nº {int(novo_id)}. Escolha outro número.")
            gravar(montar_registro(int(novo_id), dados_novo), novo=True)
            aviso("ok", f"Semáforo nº {int(novo_id)} cadastrado.")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

with aba_exportar:
    st.subheader("Exportar para planilha")
    st.write(
        "Gera uma planilha com **todos os semáforos do banco**, nas mesmas colunas da "
        "planilha original. Serve de backup e para consultar os dados fora do sistema."
    )
    if st.button("Gerar planilha com os dados atuais"):
        linhas = linhas_para_exportar()
        st.session_state["export"] = {
            "total": len(linhas),
            "dia": date.today().isoformat(),
            "xlsx": gerar_xlsx(linhas),
            "csv": gerar_csv(linhas),
        }
    exp = st.session_state.get("export")
    if exp:
        st.success(f"Planilha pronta: {exp['total']} semáforos (dados de {exp['dia']}).")
        c1, c2 = st.columns(2)
        c1.download_button(
            "Baixar Excel (.xlsx)", exp["xlsx"], file_name=f"semaforos_{exp['dia']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        c2.download_button(
            "Baixar CSV (.csv)", exp["csv"], file_name=f"semaforos_{exp['dia']}.csv",
            mime="text/csv",
        )
        st.caption("Depois de editar semáforos, gere a planilha de novo para incluir as mudanças.")
