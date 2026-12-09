// Consulta única do relatório financeiro (substitui 1 + C + 2M consultas).
// Uma linha por matrícula; curso sem matrícula vem com enrollment_id nulo.
// O pagamento de cada matrícula é o primeiro gravado, como no db.get original.

const COURSE_ENROLLMENT_ROWS_SQL = `
    SELECT c.id      AS course_id,
           c.title   AS course_title,
           e.id      AS enrollment_id,
           u.id      AS user_id,
           u.name    AS user_name,
           p.id      AS payment_id,
           p.amount  AS payment_amount,
           p.status  AS payment_status
      FROM courses c
      LEFT JOIN enrollments e ON e.course_id = c.id
      LEFT JOIN users u       ON u.id = e.user_id
      LEFT JOIN payments p    ON p.id = (SELECT MIN(p2.id) FROM payments p2 WHERE p2.enrollment_id = e.id)
     ORDER BY c.id, e.id`;

function findCourseEnrollmentRows(db) {
    return db.all(COURSE_ENROLLMENT_ROWS_SQL);
}

module.exports = { findCourseEnrollmentRows };
