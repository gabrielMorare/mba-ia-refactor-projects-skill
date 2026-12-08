// Erros de domínio. A mensagem é o texto que a API já devolvia; o status HTTP de cada tipo é
// decidido no middleware de erro, não aqui.
class AppError extends Error {
    constructor(message, cause) {
        super(message, cause ? { cause } : undefined);
        this.name = this.constructor.name;
    }
}

class ValidationError extends AppError {}
class NotFoundError extends AppError {}
class PaymentDeniedError extends AppError {}
class DataAccessError extends AppError {}

// Executa um passo de acesso a dados; se falhar, troca o erro técnico pela mensagem da API.
async function orFail(operation, message) {
    try {
        return await operation();
    } catch (error) {
        if (error instanceof AppError) throw error;
        throw new DataAccessError(message, error);
    }
}

module.exports = { AppError, ValidationError, NotFoundError, PaymentDeniedError, DataAccessError, orFail };
