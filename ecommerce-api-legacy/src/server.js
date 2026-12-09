// Ponto de entrada: carrega a config, abre o banco, cria o schema/seed e sobe o servidor.

function loadConfig() {
    try {
        return require('./config');
    } catch (error) {
        // O logger depende da config, então esta é a única saída direta no console.
        process.stderr.write(`Falha ao iniciar: ${error.message}\n`);
        process.exit(1);
    }
}

const config = loadConfig();
const logger = require('./utils/logger');
const Database = require('./config/database');
const { initializeSchema } = require('./config/schema');
const createApp = require('./app');

async function start() {
    const database = Database.open();
    await initializeSchema(database);

    const app = createApp({ database, config });
    app.listen(config.port, config.host, () => {
        logger.info(`Frankenstein LMS rodando em http://${config.host}:${config.port}`);
    });
}

start().catch((error) => {
    logger.error('Falha ao iniciar a aplicação', error);
    process.exit(1);
});
