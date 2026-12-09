// Regras do checkout: busca o curso ativo, encontra ou cria o aluno, autoriza o pagamento e
// grava matrícula, pagamento e auditoria numa única transação.
const courseModel = require('../models/courseModel');
const userModel = require('../models/userModel');
const enrollmentModel = require('../models/enrollmentModel');
const paymentModel = require('../models/paymentModel');
const auditLogModel = require('../models/auditLogModel');
const { maskCardNumber } = require('./paymentGateway');
const { hashPassword, generateRandomPassword } = require('../utils/password');
const { NotFoundError, PaymentDeniedError, orFail } = require('../utils/errors');
const BoundedCache = require('../utils/boundedCache');

const MAX_CACHED_CHECKOUTS = 1000;

class CheckoutService {
    constructor({ database, paymentGateway, logger }) {
        this.database = database;
        this.paymentGateway = paymentGateway;
        this.logger = logger;
        this.lastCheckoutByUser = new BoundedCache(MAX_CACHED_CHECKOUTS);
    }

    // Retorna { enrollmentId }; lança erro de domínio com a mensagem original da API.
    async checkout(order) {
        // Pagamento recusado não é erro de banco: a transação confirma o aluno criado,
        // como no fluxo original, e só depois a recusa vira erro.
        const outcome = await this.database.transaction((tx) => this.processOrder(tx, order));
        if (outcome.denied) throw new PaymentDeniedError('Pagamento recusado');

        this.cacheLastCheckout(outcome.userId, outcome.courseTitle);
        return { enrollmentId: outcome.enrollmentId };
    }

    async processOrder(tx, order) {
        const course = await this.findActiveCourse(tx, order.courseId);
        const userId = await this.findOrCreateUser(tx, order);

        this.logger.info(`Processando pagamento: curso=${order.courseId} usuario=${userId} cartao=${maskCardNumber(order.cardNumber)}`);
        const status = this.paymentGateway.authorize(order.cardNumber);
        if (status === paymentModel.PAYMENT_STATUS.DENIED) return { denied: true };

        const enrollmentId = await orFail(
            () => enrollmentModel.create(tx, { userId, courseId: order.courseId }), 'Erro Matrícula');
        await orFail(
            () => paymentModel.create(tx, { enrollmentId, amount: course.price, status }), 'Erro Pagamento');
        await this.recordAudit(tx, `Checkout curso ${order.courseId} por ${userId}`);

        return { denied: false, userId, enrollmentId, courseTitle: course.title };
    }

    async findActiveCourse(tx, courseId) {
        const course = await orFail(() => courseModel.findActiveById(tx, courseId), 'Erro DB');
        if (!course) throw new NotFoundError('Curso não encontrado');
        return course;
    }

    async findOrCreateUser(tx, { name, email, password }) {
        const existing = await orFail(() => userModel.findIdByEmail(tx, email), 'Erro DB');
        if (existing) return existing.id;

        // Sem senha informada, a conta recebe uma senha aleatória não divulgada.
        const passwordHash = await hashPassword(password || generateRandomPassword());
        return orFail(() => userModel.create(tx, { name, email, passwordHash }), 'Erro ao criar usuário');
    }

    // A auditoria nunca derrubou o checkout; a falha agora é registrada em vez de ignorada.
    async recordAudit(tx, action) {
        try {
            await auditLogModel.create(tx, action);
        } catch (error) {
            this.logger.warn('Falha ao gravar audit_logs do checkout', error);
        }
    }

    cacheLastCheckout(userId, courseTitle) {
        const key = `last_checkout_${userId}`;
        this.logger.debug(`Salvando no cache: ${key}`);
        this.lastCheckoutByUser.set(key, courseTitle);
    }
}

module.exports = CheckoutService;
