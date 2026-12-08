"""Autenticação das rotas administrativas pelo header X-Admin-Token."""
import hmac
import logging
from functools import wraps

from flask import current_app, jsonify, request

logger = logging.getLogger(__name__)

HEADER_TOKEN_ADMIN = "X-Admin-Token"


def requer_token_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        enviado = request.headers.get(HEADER_TOKEN_ADMIN, "")
        esperado = current_app.config["ADMIN_TOKEN"]
        if not hmac.compare_digest(enviado.encode(), esperado.encode()):
            logger.warning("Acesso negado à rota administrativa %s", request.path)
            return jsonify({"erro": "Não autorizado", "sucesso": False}), 401
        return view(*args, **kwargs)

    return wrapper
