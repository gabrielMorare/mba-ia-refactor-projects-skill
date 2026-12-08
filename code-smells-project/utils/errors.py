"""Erros de domínio. O tratamento central (middlewares/error_handler.py) os traduz em HTTP."""


class ValidacaoError(Exception):
    """Entrada inválida: 400 com {"erro": mensagem}."""

    def __init__(self, mensagem):
        super().__init__(mensagem)
        self.mensagem = mensagem


class RegraNegocioError(Exception):
    """Regra de negócio violada: 400 com {"erro": mensagem, "sucesso": false}."""

    def __init__(self, mensagem):
        super().__init__(mensagem)
        self.mensagem = mensagem


class EstoqueInsuficienteError(Exception):
    """A baixa atômica de estoque não encontrou saldo suficiente."""

    def __init__(self, produto_id):
        super().__init__(f"estoque insuficiente para o produto {produto_id}")
        self.produto_id = produto_id


class BancoIndisponivelError(Exception):
    """O banco de dados não respondeu à verificação de saúde."""
