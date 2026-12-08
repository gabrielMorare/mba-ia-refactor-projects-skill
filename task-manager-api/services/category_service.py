"""Regras de negócio de categorias."""
from sqlalchemy import func

from database import commit_or_raise, db
from models.category import Category
from models.task import Task
from utils import validators
from utils.constants import DEFAULT_COLOR
from utils.errors import NotFoundError, ValidationError


def list_categories_with_task_count():
    """Categorias e a quantidade de tasks de cada uma, com uma consulta agregada (sem N+1)."""
    counts = dict(db.session.query(Task.category_id, func.count(Task.id)).group_by(Task.category_id).all())
    return [(category, counts.get(category.id, 0)) for category in Category.query.all()]


def get_category(category_id):
    category = db.session.get(Category, category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def create_category(data):
    validators.require_json_object(data)
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')

    category = Category(
        name=name,
        description=data.get('description', ''),
        color=data.get('color', DEFAULT_COLOR),
    )
    db.session.add(category)
    commit_or_raise('Erro ao criar categoria')
    return category


def update_category(category_id, data):
    category = get_category(category_id)
    validators.require_json_object_or_empty(data)

    for field in ('name', 'description', 'color'):
        if field in data:
            setattr(category, field, data[field])

    commit_or_raise('Erro ao atualizar')
    return category


def delete_category(category_id):
    """Apaga a categoria; o relacionamento Category.tasks zera o category_id das tasks dela."""
    category = get_category(category_id)
    db.session.delete(category)
    commit_or_raise('Erro ao deletar')
