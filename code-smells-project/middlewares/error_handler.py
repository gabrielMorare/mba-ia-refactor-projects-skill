"""Tratamento central de erros, no formato de resposta que a API já usava."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import RegraNegocioError, ValidacaoError

logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INTERNO = "Erro interno do servidor"


def registrar_tratamento_de_erros(app):
    @app.errorhandler(ValidacaoError)
    def tratar_validacao(erro):
        return jsonify({"erro": erro.mensagem}), 400

    @app.errorhandler(RegraNegocioError)
    def tratar_regra_de_negocio(erro):
        return jsonify({"erro": erro.mensagem, "sucesso": False}), 400

    @app.errorhandler(Exception)
    def tratar_inesperado(erro):
        if isinstance(erro, HTTPException):
            return erro
        logger.exception("Erro não tratado")
        return jsonify({"erro": MENSAGEM_ERRO_INTERNO}), 500
