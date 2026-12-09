"""Tratamento central de erros, no formato {"error": mensagem} que a API já usava."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import ApiError

logger = logging.getLogger(__name__)

INTERNAL_ERROR_MESSAGE = 'Erro interno'


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({'error': error.message}), error.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if isinstance(error, HTTPException):
            return error
        logger.exception('Erro não tratado')
        return jsonify({'error': INTERNAL_ERROR_MESSAGE}), 500
