"""Instância do SQLAlchemy e gravação com tratamento de falha."""
import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from utils.errors import PersistenceError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit_or_raise(failure_message):
    """Confirma a transação; em falha desfaz, registra a causa e levanta PersistenceError."""
    try:
        db.session.commit()
    except SQLAlchemyError as error:
        db.session.rollback()
        logger.exception("Falha ao gravar no banco")
        raise PersistenceError(failure_message) from error
