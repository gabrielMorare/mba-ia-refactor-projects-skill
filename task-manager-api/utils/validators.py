"""Validadores de entrada. Levantam ValidationError com as mensagens que a API já usava."""
import re
from datetime import datetime
from numbers import Real

from utils.constants import (
    DUE_DATE_FORMAT,
    EMAIL_PATTERN,
    MAX_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_PASSWORD_LENGTH,
    MIN_PRIORITY,
    MIN_TITLE_LENGTH,
    VALID_ROLES,
    VALID_STATUSES,
)
from utils.errors import ValidationError

INVALID_DATA_MESSAGE = "Dados inválidos"


def require_json_object(data):
    """Corpo ausente, vazio ou que não é objeto JSON."""
    if not data or not isinstance(data, dict):
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data


def require_json_object_or_empty(data):
    """Como require_json_object, mas aceita {} (rotas que já aceitavam corpo vazio)."""
    if not isinstance(data, dict):
        raise ValidationError(INVALID_DATA_MESSAGE)
    return data


def validate_title_length(title):
    if not isinstance(title, str):
        raise ValidationError("Título inválido")
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError("Título muito curto")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError("Título muito longo")


def validate_status(status):
    if not isinstance(status, str) or status not in VALID_STATUSES:
        raise ValidationError("Status inválido")


def validate_priority(priority):
    if not isinstance(priority, Real):
        raise ValidationError("Prioridade inválida")
    if priority < MIN_PRIORITY or priority > MAX_PRIORITY:
        raise ValidationError(f"Prioridade deve ser entre {MIN_PRIORITY} e {MAX_PRIORITY}")


def parse_due_date(value, error_message):
    try:
        return datetime.strptime(value, DUE_DATE_FORMAT)
    except (TypeError, ValueError) as error:
        raise ValidationError(error_message) from error


def normalize_tags(tags):
    if isinstance(tags, list):
        return ",".join(tags)
    return tags


def validate_email(email):
    if not isinstance(email, str) or not re.match(EMAIL_PATTERN, email):
        raise ValidationError("Email inválido")


def validate_password(password, too_short_message):
    if not isinstance(password, str):
        raise ValidationError("Senha inválida")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(too_short_message)


def validate_role(role):
    if not isinstance(role, str) or role not in VALID_ROLES:
        raise ValidationError("Role inválido")


def parse_int_param(value, name):
    try:
        return int(value)
    except ValueError as error:
        raise ValidationError(f"Parâmetro {name} inválido") from error
