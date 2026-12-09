const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

function createAdminRoutes({ financialReportController, requireAdmin }) {
    const router = express.Router();
    router.get('/admin/financial-report', requireAdmin, asyncHandler(financialReportController.getReport));
    return router;
}

module.exports = createAdminRoutes;
