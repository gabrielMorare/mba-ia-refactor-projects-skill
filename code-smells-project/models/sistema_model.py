"""Consultas de sistema: saúde do banco e operações administrativas."""
import sqlite3

from database import conectar_somente_leitura, get_db
from utils.errors import BancoIndisponivelError, ValidacaoError

SQL_CONTAGENS = """
    SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
           (SELECT COUNT(*) FROM usuarios) AS usuarios,
           (SELECT COUNT(*) FROM pedidos) AS pedidos
"""
# Ordem de exclusão: filhos antes dos pais.
SQL_RESET = (
    "DELETE FROM itens_pedido",
    "DELETE FROM pedidos",
    "DELETE FROM produtos",
    "DELETE FROM usuarios",
)
PREFIXO_LEITURA = "SELECT"


def contar_registros():
    try:
        return dict(get_db().execute(SQL_CONTAGENS).fetchone())
    except sqlite3.Error as erro:
        raise BancoIndisponivelError(str(erro)) from erro


def resetar_banco():
    conexao = get_db()
    with conexao:
        for sql in SQL_RESET:
            conexao.execute(sql)


def executar_consulta_leitura(consulta):
    """Executa uma única instrução SELECT numa conexão que recusa escrita."""
    if not consulta.lstrip().upper().startswith(PREFIXO_LEITURA):
        raise ValidacaoError("Apenas uma instrução SELECT é permitida")
    conexao = conectar_somente_leitura()
    try:
        linhas = conexao.execute(consulta).fetchall()
    except sqlite3.Error as erro:
        raise ValidacaoError("Query inválida") from erro
    finally:
        conexao.close()
    return [dict(linha) for linha in linhas]
