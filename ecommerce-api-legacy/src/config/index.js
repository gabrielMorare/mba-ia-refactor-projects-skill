// Configuração lida do ambiente. Único módulo do projeto que acessa process.env.
// Configuração não secreta tem default seguro de desenvolvimento; segredo não tem default.

function required(name) {
    const value = process.env[name];
    if (!value) {
        throw new Error(`Variável de ambiente obrigatória ausente: ${name} (veja .env.example)`);
    }
    return value;
}

const config = Object.freeze({
    port: Number(process.env.PORT) || 3000,
    host: process.env.HOST || '127.0.0.1',
    logLevel: process.env.LOG_LEVEL || 'info',
    paymentGatewayKey: required('PAYMENT_GATEWAY_KEY'),
    adminToken: required('ADMIN_TOKEN'),
});

module.exports = config;
