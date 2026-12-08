// Regras do relatório financeiro: receita por curso soma só pagamentos PAID; cada matrícula
// lista o aluno ('Unknown' se o usuário não existe mais) e o valor pago (0 sem pagamento).
const financialReportModel = require('../models/financialReportModel');
const { PAYMENT_STATUS } = require('../models/paymentModel');
const { orFail } = require('../utils/errors');

const UNKNOWN_STUDENT = 'Unknown';
const NO_PAYMENT_AMOUNT = 0;

function toStudentEntry(row) {
    return {
        student: row.user_id !== null ? row.user_name : UNKNOWN_STUDENT,
        paid: row.payment_id !== null ? row.payment_amount : NO_PAYMENT_AMOUNT,
    };
}

function buildReport(rows) {
    const coursesById = new Map();
    for (const row of rows) {
        if (!coursesById.has(row.course_id)) {
            coursesById.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
        }
        if (row.enrollment_id === null) continue;

        const courseData = coursesById.get(row.course_id);
        if (row.payment_status === PAYMENT_STATUS.PAID) courseData.revenue += row.payment_amount;
        courseData.students.push(toStudentEntry(row));
    }
    return [...coursesById.values()];
}

class FinancialReportService {
    constructor({ database }) {
        this.database = database;
    }

    async getReport() {
        const rows = await orFail(() => financialReportModel.findCourseEnrollmentRows(this.database), 'Erro DB');
        return buildReport(rows);
    }
}

module.exports = FinancialReportService;
