// Raiz de composição: monta services, controllers e rotas sobre o banco recebido.
// Não abre conexão nem chama listen (isso fica no server.js).
const express = require('express');

const { PaymentGateway } = require('./services/paymentGateway');
const CheckoutService = require('./services/checkoutService');
const FinancialReportService = require('./services/financialReportService');
const UserService = require('./services/userService');
const createCheckoutController = require('./controllers/checkoutController');
const createFinancialReportController = require('./controllers/financialReportController');
const createUserController = require('./controllers/userController');
const createCheckoutRoutes = require('./routes/checkoutRoutes');
const createAdminRoutes = require('./routes/adminRoutes');
const createUserRoutes = require('./routes/userRoutes');
const createRequireAdmin = require('./middlewares/requireAdmin');
const errorHandler = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

function createApp({ database, config }) {
    const checkoutService = new CheckoutService({
        database,
        paymentGateway: new PaymentGateway(config.paymentGatewayKey),
        logger,
    });
    const financialReportService = new FinancialReportService({ database });
    const userService = new UserService({ database });
    const requireAdmin = createRequireAdmin(config.adminToken);

    const app = express();
    app.use(express.json());
    app.use('/api', createCheckoutRoutes({ checkoutController: createCheckoutController({ checkoutService }) }));
    app.use('/api', createAdminRoutes({
        financialReportController: createFinancialReportController({ financialReportService }),
        requireAdmin,
    }));
    app.use('/api', createUserRoutes({ userController: createUserController({ userService }), requireAdmin }));
    app.use(errorHandler);
    return app;
}

module.exports = createApp;
