from flask import Blueprint

from controllers import sistema_controller
from middlewares.auth import requer_token_admin

sistema_bp = Blueprint("sistema", __name__)

sistema_bp.add_url_rule("/", "index", sistema_controller.index, methods=["GET"])
sistema_bp.add_url_rule("/health", "health_check", sistema_controller.health_check, methods=["GET"])
sistema_bp.add_url_rule("/admin/reset-db", "reset_database", requer_token_admin(sistema_controller.resetar_banco), methods=["POST"])
sistema_bp.add_url_rule("/admin/query", "executar_query", requer_token_admin(sistema_controller.executar_query), methods=["POST"])
