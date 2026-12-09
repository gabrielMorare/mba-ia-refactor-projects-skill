"""Notificações de pedido (simuladas por log, como no original). Só identificadores, sem dado pessoal."""
import logging

logger = logging.getLogger(__name__)


def notificar_pedido_criado(pedido_id, usuario_id):
    logger.info("ENVIANDO EMAIL: pedido %s criado para usuario_id=%s", pedido_id, usuario_id)
    logger.info("ENVIANDO SMS: pedido %s recebido", pedido_id)
    logger.info("ENVIANDO PUSH: novo pedido %s recebido pelo sistema", pedido_id)


def notificar_pedido_aprovado(pedido_id):
    logger.info("NOTIFICAÇÃO: pedido %s aprovado, preparar envio", pedido_id)


def notificar_pedido_cancelado(pedido_id):
    logger.info("NOTIFICAÇÃO: pedido %s cancelado, devolver estoque", pedido_id)
