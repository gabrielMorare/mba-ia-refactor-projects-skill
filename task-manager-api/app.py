"""Ponto de entrada: compõe a aplicação e sobe o servidor."""
import logging
import sys

from flask import Flask
from flask_cors import CORS

import models  # noqa: F401  (registra as tabelas antes do create_all)
from config import ConfigError, load_settings
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes

logger = logging.getLogger(__name__)


def create_app(settings=None):
    settings = settings or load_settings()
    logging.basicConfig(
        level=settings['LOG_LEVEL'],
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )

    app = Flask(__name__)
    app.config.update(settings)
    CORS(app)

    db.init_app(app)
    register_error_handlers(app)
    register_routes(app)

    with app.app_context():
        db.create_all()
    return app


if __name__ == '__main__':
    try:
        application = create_app()
    except ConfigError as error:
        sys.exit(f'Erro de configuração: {error}')

    host, port = application.config['HOST'], application.config['PORT']
    logger.info('Servidor iniciado em http://%s:%s', host, port)
    application.run(host=host, port=port, debug=application.config['DEBUG'])
