// Lê e valida o corpo do checkout, chama o service e monta a resposta original.
// Os nomes dos campos do JSON (usr, eml, pwd, c_id, card) são contrato da API e não mudam.
const { ValidationError } = require('../utils/errors');

const HTTP_OK = 200;

function isMissing(value) {
    return value === undefined || value === null;
}

function parseOrder(body = {}) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body;

    if (!name || !email || !courseId || !cardNumber) throw new ValidationError('Bad Request');
    if (typeof cardNumber !== 'string') throw new ValidationError('Bad Request');
    if (!isMissing(password) && typeof password !== 'string') throw new ValidationError('Bad Request');

    return { name, email, password, courseId, cardNumber };
}

function createCheckoutController({ checkoutService }) {
    return {
        async checkout(req, res) {
            const order = parseOrder(req.body);
            const { enrollmentId } = await checkoutService.checkout(order);
            res.status(HTTP_OK).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
        },
    };
}

module.exports = createCheckoutController;
