// Acesso a dados da tabela audit_logs. `db` é a conexão ou a transação em curso (run/get/all).

function create(db, action) {
    return db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
}

module.exports = { create };
