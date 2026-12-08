"""Acesso a dados de produtos (consultas parametrizadas)."""
from database import get_db

CAMPOS_PRODUTO = ("id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em")

SQL_LISTAR = "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos"
SQL_BUSCAR_POR_ID = (
    "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos WHERE id = ?"
)
SQL_INSERIR = "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)"
SQL_ATUALIZAR = (
    "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?"
)
SQL_DELETAR = "DELETE FROM produtos WHERE id = ?"

FILTRO_TERMO = "(nome LIKE ? OR descricao LIKE ?)"
FILTRO_CATEGORIA = "categoria = ?"
FILTRO_PRECO_MIN = "preco >= ?"
FILTRO_PRECO_MAX = "preco <= ?"


def para_dict(linha):
    return {campo: linha[campo] for campo in CAMPOS_PRODUTO}


def listar():
    return [para_dict(linha) for linha in get_db().execute(SQL_LISTAR).fetchall()]


def buscar_por_id(produto_id):
    linha = get_db().execute(SQL_BUSCAR_POR_ID, (produto_id,)).fetchone()
    return para_dict(linha) if linha else None


def buscar_por_ids(produto_ids):
    """Carrega vários produtos numa consulta só; devolve {id: produto}."""
    ids = list(dict.fromkeys(produto_ids))
    if not ids:
        return {}
    marcadores = ", ".join("?" for _ in ids)
    sql = SQL_LISTAR + " WHERE id IN (" + marcadores + ")"
    linhas = get_db().execute(sql, ids).fetchall()
    return {linha["id"]: para_dict(linha) for linha in linhas}


def pesquisar(termo, categoria=None, preco_min=None, preco_max=None):
    filtros, parametros = [], []
    if termo:
        filtros.append(FILTRO_TERMO)
        parametros += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        filtros.append(FILTRO_CATEGORIA)
        parametros.append(categoria)
    if preco_min:
        filtros.append(FILTRO_PRECO_MIN)
        parametros.append(preco_min)
    if preco_max:
        filtros.append(FILTRO_PRECO_MAX)
        parametros.append(preco_max)
    sql = SQL_LISTAR + " WHERE " + " AND ".join(["1=1"] + filtros)
    return [para_dict(linha) for linha in get_db().execute(sql, parametros).fetchall()]


def criar(nome, descricao, preco, estoque, categoria):
    conexao = get_db()
    with conexao:
        cursor = conexao.execute(SQL_INSERIR, (nome, descricao, preco, estoque, categoria))
    return cursor.lastrowid


def atualizar(produto_id, nome, descricao, preco, estoque, categoria):
    conexao = get_db()
    with conexao:
        conexao.execute(SQL_ATUALIZAR, (nome, descricao, preco, estoque, categoria, produto_id))
    return True


def deletar(produto_id):
    conexao = get_db()
    with conexao:
        conexao.execute(SQL_DELETAR, (produto_id,))
    return True
