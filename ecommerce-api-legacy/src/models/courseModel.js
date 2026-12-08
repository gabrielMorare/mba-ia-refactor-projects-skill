// Acesso a dados da tabela courses. `db` é a conexão ou a transação em curso (run/get/all).

const ACTIVE = 1;

function findActiveById(db, id) {
    return db.get('SELECT * FROM courses WHERE id = ? AND active = ?', [id, ACTIVE]);
}

module.exports = { findActiveById };
