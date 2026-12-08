// Acesso a dados da tabela enrollments. `db` é a conexão ou a transação em curso (run/get/all).

async function create(db, { userId, courseId }) {
    const { lastID } = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
        [userId, courseId]);
    return lastID;
}

module.exports = { create };
