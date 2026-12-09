// Tratamento central de erro: traduz erros de domínio no status e no texto que a API já usava;
// erro inesperado é registrado no log e respondido com mensagem genérica, sem stack trace.
const http = require('http');
const logger = require('../utils/logger');
const {
    ValidationError, NotFoundError, PaymentDeniedError, DataAccessError,
} = require('../utils/errors');

const HTTP_BAD_REQUEST = 400;
const HTTP_NOT_FOUND = 404;
const HTTP_INTERNAL_ERROR = 500;

const STATUS_BY_ERROR = new Map([
    [ValidationError, HTTP_BAD_REQUEST],
    [PaymentDeniedError, HTTP_BAD_REQUEST],
    [NotFoundError, HTTP_NOT_FOUND],
    [DataAccessError, HTTP_INTERNAL_ERROR],
]);

function isClientError(status) {
    return Number.isInteger(status) && status >= HTTP_BAD_REQUEST && status < HTTP_INTERNAL_ERROR;
}

// eslint-disable-next-line no-unused-vars -- o Express reconhece o middleware de erro pelos 4 argumentos
function errorHandler(err, req, res, next) {
    const domainStatus = STATUS_BY_ERROR.get(err.constructor);
    if (domainStatus) {
        if (domainStatus === HTTP_INTERNAL_ERROR) logger.error(`${req.method} ${req.path}: ${err.message}`, err.cause);
        return res.status(domainStatus).send(err.message);
    }

    // Erros do próprio Express/body-parser (ex.: JSON malformado) já trazem um status 4xx.
    if (isClientError(err.status)) return res.status(err.status).send(http.STATUS_CODES[err.status]);

    logger.error(`${req.method} ${req.path}: erro inesperado`, err);
    return res.status(HTTP_INTERNAL_ERROR).send('Erro interno');
}

module.exports = errorHandler;
