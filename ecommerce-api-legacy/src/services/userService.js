// Regras de usuário. A exclusão apaga só a linha de users: matrículas e pagamentos ficam,
// como no comportamento original (o domínio não muda nesta refatoração).
const userModel = require('../models/userModel');
const { orFail } = require('../utils/errors');

class UserService {
    constructor({ database }) {
        this.database = database;
    }

    async deleteUser(id) {
        await orFail(() => userModel.deleteById(this.database, id), 'Erro DB');
    }
}

module.exports = UserService;
