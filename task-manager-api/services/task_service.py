"""Regras de negócio de tasks: validação, consulta e escrita."""
from sqlalchemy import func
from sqlalchemy.orm import selectinload

from database import commit_or_raise, db
from models.category import Category
from models.task import Task
from models.user import User
from utils import validators
from utils.constants import DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_DONE, VALID_STATUSES
from utils.errors import NotFoundError, ValidationError
from utils.helpers import calculate_percentage, utc_now

TASK_NOT_FOUND = 'Task não encontrada'
USER_NOT_FOUND = 'Usuário não encontrado'
CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def list_tasks_with_relations():
    """Todas as tasks com usuário e categoria carregados em consultas únicas (sem N+1)."""
    return Task.query.options(selectinload(Task.user), selectinload(Task.category)).all()


def get_task(task_id):
    task = db.session.get(Task, task_id)
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def _ensure_user_exists(user_id):
    if user_id and db.session.get(User, user_id) is None:
        raise NotFoundError(USER_NOT_FOUND)


def _ensure_category_exists(category_id):
    if category_id and db.session.get(Category, category_id) is None:
        raise NotFoundError(CATEGORY_NOT_FOUND)


def create_task(data):
    validators.require_json_object(data)
    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')
    validators.validate_title_length(title)

    status = data.get('status', DEFAULT_STATUS)
    priority = data.get('priority', DEFAULT_PRIORITY)
    validators.validate_status(status)
    validators.validate_priority(priority)
    _ensure_user_exists(data.get('user_id'))
    _ensure_category_exists(data.get('category_id'))

    task = Task(
        title=title,
        description=data.get('description', ''),
        status=status,
        priority=priority,
        user_id=data.get('user_id'),
        category_id=data.get('category_id'),
    )
    if data.get('due_date'):
        task.due_date = validators.parse_due_date(data['due_date'], 'Formato de data inválido. Use YYYY-MM-DD')
    if data.get('tags'):
        task.tags = validators.normalize_tags(data['tags'])

    db.session.add(task)
    commit_or_raise('Erro ao criar task')
    return task


def update_task(task_id, data):
    """Aplica os campos enviados na mesma ordem de validação da versão original."""
    task = get_task(task_id)
    validators.require_json_object(data)

    if 'title' in data:
        validators.validate_title_length(data['title'])
        task.title = data['title']
    if 'description' in data:
        task.description = data['description']
    if 'status' in data:
        validators.validate_status(data['status'])
        task.status = data['status']
    if 'priority' in data:
        validators.validate_priority(data['priority'])
        task.priority = data['priority']
    if 'user_id' in data:
        _ensure_user_exists(data['user_id'])
        task.user_id = data['user_id']
    if 'category_id' in data:
        _ensure_category_exists(data['category_id'])
        task.category_id = data['category_id']
    if 'due_date' in data:
        due_date = data['due_date']
        task.due_date = validators.parse_due_date(due_date, 'Formato de data inválido') if due_date else None
    if 'tags' in data:
        task.tags = validators.normalize_tags(data['tags'])

    task.updated_at = utc_now()
    commit_or_raise('Erro ao atualizar')
    return task


def delete_task(task_id):
    task = get_task(task_id)
    db.session.delete(task)
    commit_or_raise('Erro ao deletar')


def search_tasks(text, status, priority, user_id):
    query = Task.query
    if text:
        pattern = f'%{text}%'
        query = query.filter(db.or_(Task.title.like(pattern), Task.description.like(pattern)))
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == validators.parse_int_param(priority, 'priority'))
    if user_id:
        query = query.filter(Task.user_id == validators.parse_int_param(user_id, 'user_id'))
    return query.all()


def count_by_status():
    """Quantidade de tasks por status numa única consulta agregada."""
    rows = db.session.query(Task.status, func.count(Task.id)).group_by(Task.status).all()
    return dict(rows)


def list_overdue_tasks(now=None):
    """Tasks atrasadas; o banco filtra pelo prazo e o model decide pela regra de status."""
    now = now or utc_now()
    candidates = (
        Task.query.filter(Task.due_date.isnot(None), Task.due_date < now)
        .order_by(Task.id)
        .all()
    )
    return [task for task in candidates if task.is_overdue(now)]


def task_stats():
    counts = count_by_status()
    total = sum(counts.values())
    done = counts.get(STATUS_DONE, 0)
    stats = {status: counts.get(status, 0) for status in VALID_STATUSES}
    stats.update({
        'total': total,
        'overdue': len(list_overdue_tasks()),
        'completion_rate': calculate_percentage(done, total),
    })
    return stats
