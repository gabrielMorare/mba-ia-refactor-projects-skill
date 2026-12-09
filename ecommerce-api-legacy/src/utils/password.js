// Hash de senha com scrypt e salt aleatório por senha (módulo nativo do Node).
const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);

const SALT_BYTES = 16;
const KEY_LENGTH = 64;
const RANDOM_PASSWORD_BYTES = 32;
const HASH_PREFIX = 'scrypt';

async function hashPassword(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const derivedKey = await scrypt(password, salt, KEY_LENGTH);
    return `${HASH_PREFIX}$${salt}$${derivedKey.toString('hex')}`;
}

// Senha aleatória nunca divulgada: usada quando a conta é criada sem senha (e no seed).
function generateRandomPassword() {
    return crypto.randomBytes(RANDOM_PASSWORD_BYTES).toString('hex');
}

module.exports = { hashPassword, generateRandomPassword };
