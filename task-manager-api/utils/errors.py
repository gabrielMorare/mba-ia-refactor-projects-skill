"""Erros de domínio. O tratamento central (middlewares/error_handler.py) os traduz em HTTP."""


class ApiError(Exception):
    """Erro com status HTTP, respondido como {"error": mensagem}."""

    status_code = 500

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class ValidationError(ApiError):
    status_code = 400


class AuthenticationError(ApiError):
    status_code = 401


class AuthorizationError(ApiError):
    status_code = 403


class NotFoundError(ApiError):
    status_code = 404


class ConflictError(ApiError):
    status_code = 409


class PersistenceError(ApiError):
    """Falha ao gravar no banco; a mensagem é a mesma que a API já devolvia."""

    status_code = 500
