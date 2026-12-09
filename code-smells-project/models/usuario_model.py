"""Acesso a dados de usuários. A senha (hash) nunca sai deste módulo nos dados públicos."""
from constants import TIPO_USUARIO_PADRAO
from database import get_db

CAMPOS_PUBLICOS = ("id", "nome", "email", "tipo", "criado_em")

SQL_LISTAR = "SELECT id, nome, email, tipo, criado_em FROM usuarios"
SQL_BUSCAR_POR_ID = "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?"
SQL_BUSCAR_CREDENCIAIS = "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id"
SQL_INSERIR = "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)"


def para_dict_publico(linha):
    return {campo: linha[campo] for campo in CAMPOS_PUBLICOS}


def listar():
    return [para_dict_publico(linha) for linha in get_db().execute(SQL_LISTAR).fetchall()]


def buscar_por_id(usuario_id):
    linha = get_db().execute(SQL_BUSCAR_POR_ID, (usuario_id,)).fetchone()
    return para_dict_publico(linha) if linha else None


def buscar_credenciais_por_email(email):
    """Uso interno do login: inclui o hash da senha para verificação."""
    return get_db().execute(SQL_BUSCAR_CREDENCIAIS, (email,)).fetchall()


def criar(nome, email, senha_hash, tipo=TIPO_USUARIO_PADRAO):
    conexao = get_db()
    with conexao:
        cursor = conexao.execute(SQL_INSERIR, (nome, email, senha_hash, tipo))
    return cursor.lastrowid
