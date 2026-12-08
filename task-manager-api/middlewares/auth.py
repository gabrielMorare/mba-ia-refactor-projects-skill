"""Autenticação por `Authorization: Bearer <token>` e exigência do papel admin."""
import logging
from functools import wraps

from flask import current_app, request

from services import auth_service
from utils.errors import AuthenticationError, AuthorizationError

logger = logging.getLogger(__name__)

BEARER_SCHEME = 'bearer'


def _user_from_authorization_header():
    scheme, _, token = request.headers.get('Authorization', '').partition(' ')
    if scheme.lower() != BEARER_SCHEME or not token.strip():
        return None
    return auth_service.resolve_token(
        token.strip(),
        current_app.config['SECRET_KEY'],
        current_app.config['TOKEN_MAX_AGE_SECONDS'],
    )


def ensure_admin():
    """Levanta 401 sem token válido e 403 se o dono do token não for admin."""
    user = _user_from_authorization_header()
    if user is None:
        logger.warning('Acesso negado sem token válido: %s %s', request.method, request.path)
        raise AuthenticationError('Token de autenticação ausente ou inválido')
    if not user.is_admin():
        logger.warning('Acesso negado a não admin: user_id=%s %s %s', user.id, request.method, request.path)
        raise AuthorizationError('Acesso restrito a administradores')
    return user


def require_admin(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        ensure_admin()
        return view(*args, **kwargs)

    return wrapper
