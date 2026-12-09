"""Hash de senha com algoritmo lento e com salt (werkzeug.security, já instalado com o Flask)."""
from werkzeug.security import check_password_hash, generate_password_hash

PREFIXOS_HASH = ("scrypt:", "pbkdf2:")


def gerar_hash(senha):
    return generate_password_hash(senha)


def verificar(senha_hash, senha_candidata):
    if not senha_hash or not eh_hash(senha_hash):
        return False
    return check_password_hash(senha_hash, senha_candidata)


def eh_hash(valor):
    """Diferencia um hash werkzeug de uma senha legada gravada em texto puro."""
    return isinstance(valor, str) and valor.startswith(PREFIXOS_HASH)
