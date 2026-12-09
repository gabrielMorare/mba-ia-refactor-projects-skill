"""Emissão e verificação do token de login (assinado com SECRET_KEY, com expiração)."""
from itsdangerous import BadSignature, URLSafeTimedSerializer

from database import db
from models.user import User

TOKEN_SALT = 'auth-token'


def _serializer(secret_key):
    return URLSafeTimedSerializer(secret_key, salt=TOKEN_SALT)


def issue_token(user, secret_key):
    return _serializer(secret_key).dumps({'user_id': user.id})


def resolve_token(token, secret_key, max_age_seconds):
    """Usuário ativo dono do token, ou None se o token for inválido, expirado ou órfão."""
    try:
        payload = _serializer(secret_key).loads(token, max_age=max_age_seconds)
    except BadSignature:
        return None
    user_id = payload.get('user_id') if isinstance(payload, dict) else None
    user = db.session.get(User, user_id) if isinstance(user_id, int) else None
    if user is None or not user.active:
        return None
    return user
