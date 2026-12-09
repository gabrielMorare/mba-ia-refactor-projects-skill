// Cria as tabelas e carrega o seed no boot (o banco é em memória e recriado a cada execução).
const { hashPassword, generateRandomPassword } = require('../utils/password');

const TABLES = [
    'CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT)',
    'CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER)',
    'CREATE TABLE enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER)',
    'CREATE TABLE payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT)',
    'CREATE TABLE audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME)',
];

async function seed(tx) {
    // A senha do usuário semeado é aleatória e nunca divulgada; só o hash é gravado.
    const seedPasswordHash = await hashPassword(generateRandomPassword());
    await tx.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        ['Leonan', 'leonan@fullcycle.com.br', seedPasswordHash]);
    await tx.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
        ['Clean Architecture', 997.00, 1, 'Docker', 497.00, 1]);
    await tx.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
    await tx.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [1, 997.00, 'PAID']);
}

async function initializeSchema(database) {
    await database.transaction(async (tx) => {
        for (const ddl of TABLES) await tx.run(ddl);
        await seed(tx);
    });
}

module.exports = { initializeSchema };
