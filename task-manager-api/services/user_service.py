"""Regras de negócio de usuários e login."""
import logging

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError

from database import commit_or_raise, db
from models.task import Task
from models.user import User
from utils import validators
from utils.constants import DEFAULT_ROLE
from utils.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
EMAIL_TAKEN = 'Email já cadastrado'
INVALID_CREDENTIALS = 'Credenciais inválidas'
MISSING_CREDENTIALS = 'Email e senha são obrigatórios'


def list_users_with_task_count():
    """Usuários e a quantidade de tasks de cada um, com uma consulta agregada (sem N+1)."""
    counts = dict(db.session.query(Task.user_id, func.count(Task.id)).group_by(Task.user_id).all())
    return [(user, counts.get(user.id, 0)) for user in User.query.all()]


def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def list_user_tasks(user_id):
    return Task.query.filter_by(user_id=user_id).all()


def _ensure_email_available(email, current_user_id=None):
    existing = User.query.filter_by(email=email).first()
    if existing and existing.id != current_user_id:
        raise ConflictError(EMAIL_TAKEN)


def create_user(data):
    validators.require_json_object(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    validators.validate_email(email)
    validators.validate_password(password, 'Senha deve ter no mínimo 4 caracteres')
    _ensure_email_available(email)
    validators.validate_role(role)

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    commit_or_raise('Erro ao criar usuário')
    return user


def update_user(user_id, data):
    user = get_user(user_id)
    validators.require_json_object(data)

    if 'name' in data:
        user.name = data['name']
    if 'email' in data:
        validators.validate_email(data['email'])
        _ensure_email_available(data['email'], current_user_id=user_id)
        user.email = data['email']
    if 'password' in data:
        validators.validate_password(data['password'], 'Senha muito curta')
        user.set_password(data['password'])
    if 'role' in data:
        validators.validate_role(data['role'])
        user.role = data['role']
    if 'active' in data:
        user.active = data['active']

    commit_or_raise('Erro ao atualizar')
    return user


def delete_user(user_id):
    """Remove o usuário e as tasks dele na mesma transação."""
    user = get_user(user_id)
    for task in Task.query.filter_by(user_id=user_id).all():
        db.session.delete(task)
    db.session.delete(user)
    commit_or_raise('Erro ao deletar')


def authenticate(data):
    validators.require_json_object(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError(MISSING_CREDENTIALS)

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        raise AuthenticationError(INVALID_CREDENTIALS)
    if not user.active:
        raise AuthorizationError('Usuário inativo')

    if user.has_legacy_password_hash():
        _upgrade_password_hash(user, password)
    return user


def _upgrade_password_hash(user, password):
    """Troca o hash MD5 legado pelo hash com salt; uma falha aqui não impede o login."""
    user.set_password(password)
    try:
        db.session.commit()
        logger.info('Hash de senha atualizado: user_id=%s', user.id)
    except SQLAlchemyError:
        db.session.rollback()
        logger.exception('Falha ao atualizar o hash de senha: user_id=%s', user.id)
