// Gateway de pagamento simulado. A chave vem da config e fica aqui para a integração real;
// nunca é logada.
const { PAYMENT_STATUS } = require('../models/paymentModel');

// Regra do simulador: cartão que começa com este prefixo é aprovado.
const APPROVED_CARD_PREFIX = '4';
const VISIBLE_CARD_DIGITS = 4;

class PaymentGateway {
    constructor(apiKey) {
        this.apiKey = apiKey;
    }

    authorize(cardNumber) {
        return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }
}

function maskCardNumber(cardNumber) {
    return `****${cardNumber.slice(-VISIBLE_CARD_DIGITS)}`;
}

module.exports = { PaymentGateway, maskCardNumber };
