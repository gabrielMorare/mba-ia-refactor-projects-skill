// Conexão SQLite em memória com API em Promise (run/get/all) e transações serializadas.
// O banco :memory: existe por conexão, então a aplicação usa uma única conexão, aberta aqui
// e injetada nos services; nenhum outro módulo abre conexão.
const sqlite3 = require('sqlite3');

const IN_MEMORY = ':memory:';

function promisifyConnection(connection) {
    return Object.freeze({
        run: (sql, params = []) => new Promise((resolve, reject) => {
            connection.run(sql, params, function onRun(error) {
                if (error) return reject(error);
                resolve({ lastID: this.lastID, changes: this.changes });
            });
        }),
        get: (sql, params = []) => new Promise((resolve, reject) => {
            connection.get(sql, params, (error, row) => (error ? reject(error) : resolve(row)));
        }),
        all: (sql, params = []) => new Promise((resolve, reject) => {
            connection.all(sql, params, (error, rows) => (error ? reject(error) : resolve(rows)));
        }),
        close: () => new Promise((resolve, reject) => {
            connection.close((error) => (error ? reject(error) : resolve()));
        }),
    });
}

class Database {
    constructor(connection) {
        this.executor = promisifyConnection(connection);
        this.writeQueue = Promise.resolve();
    }

    static open() {
        return new Database(new sqlite3.Database(IN_MEMORY));
    }

    // Leituras não precisam esperar a fila.
    get(sql, params) {
        return this.executor.get(sql, params);
    }

    all(sql, params) {
        return this.executor.all(sql, params);
    }

    // Escritas avulsas entram na mesma fila das transações, para não cair no meio de uma delas.
    run(sql, params) {
        return this.enqueue(() => this.executor.run(sql, params));
    }

    // Executa work(tx) entre BEGIN e COMMIT; ROLLBACK se work lançar erro.
    // Dentro de work use só o tx recebido (usar this.run ali travaria a fila).
    transaction(work) {
        return this.enqueue(async () => {
            await this.executor.run('BEGIN');
            try {
                const result = await work(this.executor);
                await this.executor.run('COMMIT');
                return result;
            } catch (error) {
                await this.executor.run('ROLLBACK');
                throw error;
            }
        });
    }

    close() {
        return this.executor.close();
    }

    enqueue(task) {
        const result = this.writeQueue.then(task);
        this.writeQueue = result.catch(() => undefined);
        return result;
    }
}

module.exports = Database;
