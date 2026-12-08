// Exige o header X-Admin-Token igual ao ADMIN_TOKEN da config (comparação em tempo constante).
const crypto = require('crypto');

const HTTP_UNAUTHORIZED = 401;
const ADMIN_TOKEN_HEADER = 'x-admin-token';

function digest(value) {
    return crypto.createHash('sha256').update(value).digest();
}

function createRequireAdmin(adminToken) {
    const expected = digest(adminToken);

    return function requireAdmin(req, res, next) {
        const provided = req.get(ADMIN_TOKEN_HEADER);
        if (!provided || !crypto.timingSafeEqual(digest(provided), expected)) {
            return res.status(HTTP_UNAUTHORIZED).send('Não autorizado');
        }
        return next();
    };
}

module.exports = createRequireAdmin;
