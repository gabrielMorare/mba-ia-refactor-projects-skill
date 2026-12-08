// Acesso a dados da tabela users. `db` é a conexão ou a transação em curso (run/get/all).

function findIdByEmail(db, email) {
    return db.get('SELECT id FROM users WHERE email = ?', [email]);
}

async function create(db, { name, email, passwordHash }) {
    const { lastID } = await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
        [name, email, passwordHash]);
    return lastID;
}

function deleteById(db, id) {
    return db.run('DELETE FROM users WHERE id = ?', [id]);
}

module.exports = { findIdByEmail, create, deleteById };
