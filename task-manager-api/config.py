"""Configuração da aplicação lida do ambiente (e de um arquivo .env, se existir).

Único módulo do projeto que lê variáveis de ambiente. Configuração não secreta tem default seguro
de desenvolvimento; segredo não tem default e a ausência dele interrompe o boot.
"""
import os

from dotenv import load_dotenv

TRUTHY_VALUES = {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    """Configuração obrigatória ausente ou inválida."""


def _required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"variável de ambiente obrigatória ausente: {name} (veja .env.example)")
    return value


def _flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in TRUTHY_VALUES


def _integer(name, default):
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as error:
        raise ConfigError(f"variável de ambiente {name} deve ser um número inteiro") from error


def load_settings():
    """Lê e valida a configuração da aplicação; falha com ConfigError se faltar um segredo."""
    load_dotenv()
    return {
        "SECRET_KEY": _required("SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": os.environ.get("DATABASE_URL", "sqlite:///tasks.db"),
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "HOST": os.environ.get("HOST", "127.0.0.1"),
        "PORT": _integer("PORT", 5000),
        "DEBUG": _flag("FLASK_DEBUG"),
        "TOKEN_MAX_AGE_SECONDS": _integer("TOKEN_MAX_AGE_SECONDS", 3600),
        "LOG_LEVEL": os.environ.get("LOG_LEVEL", "INFO").strip().upper(),
        "SEED_USER_PASSWORD": os.environ.get("SEED_USER_PASSWORD") or None,
    }


def load_smtp_settings():
    """Configuração do envio de e-mail; só é exigida quando o serviço de notificação é usado."""
    load_dotenv()
    return {
        "SMTP_HOST": os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        "SMTP_PORT": _integer("SMTP_PORT", 587),
        "SMTP_USER": _required("SMTP_USER"),
        "SMTP_PASSWORD": _required("SMTP_PASSWORD"),
    }
