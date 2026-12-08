// Exclusão de usuário com a mesma resposta em texto da API original.

const DELETED_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

function createUserController({ userService }) {
    return {
        async remove(req, res) {
            await userService.deleteUser(req.params.id);
            res.send(DELETED_MESSAGE);
        },
    };
}

module.exports = createUserController;
