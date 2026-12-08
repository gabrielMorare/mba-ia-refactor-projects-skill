"""Configuração da aplicação lida do ambiente.

Único módulo do projeto que lê variáveis de ambiente. Configuração não secreta tem default seguro
de desenvolvimento; segredo não tem default e a ausência dele interrompe o boot.
"""
import os

VALORES_VERDADEIROS = {"1", "true", "yes", "on"}


class ConfigError(RuntimeError):
    """Configuração obrigatória ausente ou inválida."""


def _obrigatoria(nome):
    valor = os.environ.get(nome, "").strip()
    if not valor:
        raise ConfigError(f"variável de ambiente obrigatória ausente: {nome} (veja .env.example)")
    return valor


def _flag(nome, padrao=False):
    valor = os.environ.get(nome)
    if valor is None:
        return padrao
    return valor.strip().lower() in VALORES_VERDADEIROS


def _inteiro(nome, padrao):
    valor = os.environ.get(nome)
    if valor is None or not valor.strip():
        return padrao
    try:
        return int(valor)
    except ValueError as erro:
        raise ConfigError(f"variável de ambiente {nome} deve ser um número inteiro") from erro


def _lista(nome, padrao):
    valor = os.environ.get(nome, padrao).strip()
    if valor == "*":
        return "*"
    return [item.strip() for item in valor.split(",") if item.strip()]


def load_settings():
    """Lê e valida toda a configuração; falha com ConfigError se faltar um segredo."""
    return {
        "SECRET_KEY": _obrigatoria("SECRET_KEY"),
        "ADMIN_TOKEN": _obrigatoria("ADMIN_TOKEN"),
        "SEED_USER_PASSWORD": os.environ.get("SEED_USER_PASSWORD") or None,
        "DATABASE": os.environ.get("DATABASE_PATH", "loja.db"),
        "HOST": os.environ.get("HOST", "127.0.0.1"),
        "PORT": _inteiro("PORT", 5000),
        "DEBUG": _flag("FLASK_DEBUG"),
        "APP_ENV": os.environ.get("APP_ENV", "desenvolvimento"),
        "CORS_ORIGINS": _lista("CORS_ORIGINS", "*"),
        "LOG_LEVEL": os.environ.get("LOG_LEVEL", "INFO").strip().upper(),
    }
