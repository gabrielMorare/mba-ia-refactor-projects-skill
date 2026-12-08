"""Controller de categorias."""
import logging

from flask import jsonify, request

from services import category_service

logger = logging.getLogger(__name__)


def list_categories():
    result = []
    for category, task_count in category_service.list_categories_with_task_count():
        data = category.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def create_category():
    category = category_service.create_category(request.get_json())
    logger.info('Categoria criada: id=%s', category.id)
    return jsonify(category.to_dict()), 201


def update_category(cat_id):
    category = category_service.update_category(cat_id, request.get_json())
    return jsonify(category.to_dict()), 200


def delete_category(cat_id):
    category_service.delete_category(cat_id)
    logger.info('Categoria deletada: id=%s', cat_id)
    return jsonify({'message': 'Categoria deletada'}), 200
