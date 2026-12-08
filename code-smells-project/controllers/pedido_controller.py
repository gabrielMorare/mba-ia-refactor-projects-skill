"""Controller de pedidos: valida a entrada e delega as regras ao pedido_service."""
from flask import jsonify, request

from services import pedido_service
from utils import validators


def criar_pedido():
    usuario_id, itens = validators.validar_pedido(request.get_json(silent=True))
    resultado = pedido_service.criar_pedido(usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_service.listar_pedidos(usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_service.listar_pedidos(), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = validators.validar_status(request.get_json(silent=True))
    pedido_service.atualizar_status(pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
