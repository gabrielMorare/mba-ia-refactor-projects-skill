"""Controller de tasks: lê a entrada, chama o serviço e monta a resposta. Loga só ids."""
import logging

from flask import jsonify, request

from services import task_service

logger = logging.getLogger(__name__)


def _with_overdue(task):
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return data


def _with_relations(task):
    data = _with_overdue(task)
    data['user_name'] = task.user.name if task.user else None
    data['category_name'] = task.category.name if task.category else None
    return data


def list_tasks():
    tasks = task_service.list_tasks_with_relations()
    return jsonify([_with_relations(task) for task in tasks]), 200


def get_task(task_id):
    return jsonify(_with_overdue(task_service.get_task(task_id))), 200


def create_task():
    task = task_service.create_task(request.get_json())
    logger.info('Task criada: id=%s', task.id)
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = task_service.update_task(task_id, request.get_json())
    logger.info('Task atualizada: id=%s', task.id)
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    task_service.delete_task(task_id)
    logger.info('Task deletada: id=%s', task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = task_service.search_tasks(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=request.args.get('priority', ''),
        user_id=request.args.get('user_id', ''),
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    return jsonify(task_service.task_stats()), 200
