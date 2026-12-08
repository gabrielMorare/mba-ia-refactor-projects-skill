"""Controller de usuários e login. Loga só ids, nunca nome, e-mail, senha ou token."""
import logging

from flask import current_app, jsonify, request

from middlewares.auth import ensure_admin
from services import auth_service, user_service
from utils.constants import PRIVILEGED_ROLES
from utils.helpers import format_date

logger = logging.getLogger(__name__)


def _requests_privileged_role(data):
    return isinstance(data, dict) and isinstance(data.get('role'), str) and data['role'] in PRIVILEGED_ROLES


def _task_summary(task):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': format_date(task.due_date),
        'overdue': task.is_overdue(),
    }


def list_users():
    result = []
    for user, task_count in user_service.list_users_with_task_count():
        data = user.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def get_user(user_id):
    data = user_service.get_user(user_id).to_dict()
    data['tasks'] = [task.to_dict() for task in user_service.list_user_tasks(user_id)]
    return jsonify(data), 200


def create_user():
    data = request.get_json()
    if _requests_privileged_role(data):
        ensure_admin()
    user = user_service.create_user(data)
    logger.info('Usuário criado: id=%s', user.id)
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    data = request.get_json()
    if _requests_privileged_role(data):
        ensure_admin()
    user = user_service.update_user(user_id, data)
    logger.info('Usuário atualizado: id=%s', user_id)
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_id)
    logger.info('Usuário deletado: id=%s', user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def list_user_tasks(user_id):
    user_service.get_user(user_id)
    tasks = user_service.list_user_tasks(user_id)
    return jsonify([_task_summary(task) for task in tasks]), 200


def login():
    user = user_service.authenticate(request.get_json())
    token = auth_service.issue_token(user, current_app.config['SECRET_KEY'])
    logger.info('Login realizado: user_id=%s', user.id)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token,
    }), 200
