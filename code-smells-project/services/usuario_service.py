"""Regras de usuário: cadastro com hash de senha e autenticação."""
from models import usuario_model
from utils import senhas

CAMPOS_LOGIN = ("id", "nome", "email", "tipo")


def criar_usuario(nome, email, senha):
    return usuario_model.criar(nome, email, senhas.gerar_hash(senha))


def autenticar(email, senha):
    """Devolve os dados públicos do usuário se a senha confere; senão None."""
    for linha in usuario_model.buscar_credenciais_por_email(email):
        if senhas.verificar(linha["senha"], senha):
            return {campo: linha[campo] for campo in CAMPOS_LOGIN}
    return None
