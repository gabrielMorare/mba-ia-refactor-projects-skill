"""Controller de relatórios."""
from flask import jsonify

from services import relatorio_service


def relatorio_vendas():
    return jsonify({"dados": relatorio_service.gerar_relatorio_vendas(), "sucesso": True}), 200
