"""Acesso a dados de pedidos e itens (JOIN único na leitura, transação na escrita)."""
from constants import PRODUTO_DESCONHECIDO, STATUS_PENDENTE
from database import get_db
from utils.errors import EstoqueInsuficienteError

SQL_LISTAR_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.id AS produto_encontrado, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""
ORDENACAO = " ORDER BY p.id, i.id"
SQL_LISTAR_TODOS = SQL_LISTAR_COM_ITENS + ORDENACAO
SQL_LISTAR_POR_USUARIO = SQL_LISTAR_COM_ITENS + " WHERE p.usuario_id = ?" + ORDENACAO

SQL_INSERIR_PEDIDO = "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)"
SQL_INSERIR_ITEM = (
    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)"
)
SQL_BAIXAR_ESTOQUE = "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?"
SQL_ATUALIZAR_STATUS = "UPDATE pedidos SET status = ? WHERE id = ?"


def listar(usuario_id=None):
    if usuario_id is None:
        linhas = get_db().execute(SQL_LISTAR_TODOS).fetchall()
    else:
        linhas = get_db().execute(SQL_LISTAR_POR_USUARIO, (usuario_id,)).fetchall()
    return _agrupar_itens(linhas)


def _agrupar_itens(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.get(linha["id"])
        if pedido is None:
            pedido = {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            }
            pedidos[linha["id"]] = pedido
        if linha["item_id"] is not None:
            pedido["itens"].append(_item_para_dict(linha))
    return list(pedidos.values())


def _item_para_dict(linha):
    produto_existe = linha["produto_encontrado"] is not None
    return {
        "produto_id": linha["produto_id"],
        "produto_nome": linha["produto_nome"] if produto_existe else PRODUTO_DESCONHECIDO,
        "quantidade": linha["quantidade"],
        "preco_unitario": linha["preco_unitario"],
    }


def criar_com_itens(usuario_id, total, itens, produtos):
    """Grava pedido, itens e baixa de estoque numa transação; desfaz tudo se faltar estoque."""
    conexao = get_db()
    with conexao:
        pedido_id = conexao.execute(SQL_INSERIR_PEDIDO, (usuario_id, STATUS_PENDENTE, total)).lastrowid
        for item in itens:
            produto_id, quantidade = item["produto_id"], item["quantidade"]
            conexao.execute(
                SQL_INSERIR_ITEM, (pedido_id, produto_id, quantidade, produtos[produto_id]["preco"])
            )
            baixa = conexao.execute(SQL_BAIXAR_ESTOQUE, (quantidade, produto_id, quantidade))
            if baixa.rowcount == 0:
                raise EstoqueInsuficienteError(produto_id)
    return pedido_id


def atualizar_status(pedido_id, novo_status):
    conexao = get_db()
    with conexao:
        conexao.execute(SQL_ATUALIZAR_STATUS, (novo_status, pedido_id))
    return True
