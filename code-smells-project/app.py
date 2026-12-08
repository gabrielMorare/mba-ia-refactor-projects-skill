"""Ponto de entrada: compõe a aplicação e sobe o servidor."""
import logging
import sys

from flask import Flask
from flask_cors import CORS

from config import ConfigError, load_settings
from database import init_db
from middlewares.error_handler import registrar_tratamento_de_erros
from routes import registrar_rotas

logger = logging.getLogger(__name__)


def create_app(settings=None):
    settings = settings or load_settings()
    logging.basicConfig(
        level=settings["LOG_LEVEL"],
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config.update(settings)
    CORS(app, origins=settings["CORS_ORIGINS"])

    init_db(app)
    registrar_tratamento_de_erros(app)
    registrar_rotas(app)
    return app


if __name__ == "__main__":
    try:
        aplicacao = create_app()
    except ConfigError as erro:
        sys.exit(f"Erro de configuração: {erro}")

    host, porta = aplicacao.config["HOST"], aplicacao.config["PORT"]
    logger.info("Servidor iniciado em http://%s:%s", host, porta)
    aplicacao.run(host=host, port=porta, debug=aplicacao.config["DEBUG"])
