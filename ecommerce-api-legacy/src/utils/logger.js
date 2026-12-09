// Logger mínimo com nível e timestamp. Registre identificadores, nunca segredos ou dados pessoais.
const { logLevel } = require('../config');

const LEVELS = Object.freeze({ debug: 10, info: 20, warn: 30, error: 40 });
const DEFAULT_LEVEL = 'info';

const threshold = LEVELS[logLevel] ?? LEVELS[DEFAULT_LEVEL];

function write(level, message, error) {
    if (LEVELS[level] < threshold) return;
    const line = `${new Date().toISOString()} [${level.toUpperCase()}] ${message}`;
    const stream = LEVELS[level] >= LEVELS.warn ? process.stderr : process.stdout;
    stream.write(line + '\n');
    if (error && error.stack) stream.write(error.stack + '\n');
}

module.exports = Object.freeze({
    debug: (message) => write('debug', message),
    info: (message) => write('info', message),
    warn: (message, error) => write('warn', message, error),
    error: (message, error) => write('error', message, error),
});
