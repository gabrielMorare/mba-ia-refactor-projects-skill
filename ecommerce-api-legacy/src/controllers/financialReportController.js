// Devolve o relatório financeiro no formato original: [{ course, revenue, students: [{ student, paid }] }].

function createFinancialReportController({ financialReportService }) {
    return {
        async getReport(req, res) {
            const report = await financialReportService.getReport();
            res.json(report);
        },
    };
}

module.exports = createFinancialReportController;
