"""Controller de sistema: rota raiz, health check e rotas administrativas."""
import logging

from flask import current_app, jsonify, request

from constants import APP_VERSION
from models import sistema_model
from utils import validators
from utils.errors import BancoIndisponivelError

logger = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": APP_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    try:
        contagens = sistema_model.contar_registros()
    except BancoIndisponivelError:
        logger.exception("Health check: banco de dados indisponível")
        return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500

    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": contagens,
        "versao": APP_VERSION,
        "ambiente": current_app.config["APP_ENV"],
        "db_path": current_app.config["DATABASE"],
        "debug": current_app.config["DEBUG"],
    }), 200


def resetar_banco():
    sistema_model.resetar_banco()
    logger.warning("Banco de dados resetado pela rota administrativa")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    consulta = validators.validar_consulta_admin(request.get_json(silent=True))
    dados = sistema_model.executar_consulta_leitura(consulta)
    return jsonify({"dados": dados, "sucesso": True}), 200
