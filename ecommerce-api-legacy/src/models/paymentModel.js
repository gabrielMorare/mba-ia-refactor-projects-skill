// Acesso a dados da tabela payments. `db` é a conexão ou a transação em curso (run/get/all).

const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

async function create(db, { enrollmentId, amount, status }) {
    const { lastID } = await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
        [enrollmentId, amount, status]);
    return lastID;
}

module.exports = { PAYMENT_STATUS, create };
