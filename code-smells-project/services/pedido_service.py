"""Regras de pedido: existência e estoque dos produtos, total, gravação atômica e notificações."""
from constants import STATUS_APROVADO, STATUS_CANCELADO
from models import pedido_model, produto_model
from services import notificacao_service
from utils.errors import EstoqueInsuficienteError, RegraNegocioError


def criar_pedido(usuario_id, itens):
    produtos = produto_model.buscar_por_ids(item["produto_id"] for item in itens)
    total = _calcular_total(itens, produtos)
    try:
        pedido_id = pedido_model.criar_com_itens(usuario_id, total, itens, produtos)
    except EstoqueInsuficienteError as erro:
        raise RegraNegocioError("Estoque insuficiente para " + produtos[erro.produto_id]["nome"]) from erro
    notificacao_service.notificar_pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def _calcular_total(itens, produtos):
    total = 0
    for item in itens:
        produto = produtos.get(item["produto_id"])
        if produto is None:
            raise RegraNegocioError("Produto " + str(item["produto_id"]) + " não encontrado")
        if produto["estoque"] < item["quantidade"]:
            raise RegraNegocioError("Estoque insuficiente para " + produto["nome"])
        total = total + (produto["preco"] * item["quantidade"])
    return total


def listar_pedidos(usuario_id=None):
    return pedido_model.listar(usuario_id)


def atualizar_status(pedido_id, novo_status):
    pedido_model.atualizar_status(pedido_id, novo_status)
    if novo_status == STATUS_APROVADO:
        notificacao_service.notificar_pedido_aprovado(pedido_id)
    if novo_status == STATUS_CANCELADO:
        notificacao_service.notificar_pedido_cancelado(pedido_id)
