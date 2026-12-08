"""Camada de banco: conexão por requisição, criação do schema, seed e migração de senhas legadas."""
import logging
import secrets
import sqlite3

from flask import current_app, g

from constants import TIPO_USUARIO_ADMIN, TIPO_USUARIO_PADRAO
from utils import senhas

logger = logging.getLogger(__name__)

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

SEED_PRODUTOS = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Usuários de demonstração; a senha vem de SEED_USER_PASSWORD (ou é aleatória), nunca do código.
SEED_USUARIOS = (
    ("Admin", "admin@loja.com", TIPO_USUARIO_ADMIN),
    ("João Silva", "joao@email.com", TIPO_USUARIO_PADRAO),
    ("Maria Santos", "maria@email.com", TIPO_USUARIO_PADRAO),
)


def conectar(caminho):
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    return conexao


def get_db():
    """Conexão da requisição atual, aberta sob demanda e fechada no teardown."""
    if "db" not in g:
        g.db = conectar(current_app.config["DATABASE"])
    return g.db


def conectar_somente_leitura():
    """Conexão separada que recusa qualquer escrita (PRAGMA query_only)."""
    conexao = conectar(current_app.config["DATABASE"])
    conexao.execute("PRAGMA query_only = ON")
    return conexao


def fechar_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def init_db(app):
    """Cria o schema, faz o seed num banco vazio e migra senhas legadas; roda uma vez no boot."""
    conexao = conectar(app.config["DATABASE"])
    try:
        with conexao:
            for ddl in SCHEMA:
                conexao.execute(ddl)
        _semear(conexao, app.config.get("SEED_USER_PASSWORD"))
        _migrar_senhas_em_texto_puro(conexao)
    finally:
        conexao.close()
    app.teardown_appcontext(fechar_db)


def _semear(conexao, senha_seed):
    total_produtos = conexao.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
    if total_produtos > 0:
        return
    usuarios = [
        (nome, email, senhas.gerar_hash(senha_seed or secrets.token_urlsafe(32)), tipo)
        for nome, email, tipo in SEED_USUARIOS
    ]
    with conexao:
        conexao.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            SEED_PRODUTOS,
        )
        conexao.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            usuarios,
        )
    logger.info("Seed aplicado: %d produtos e %d usuários", len(SEED_PRODUTOS), len(usuarios))
    if not senha_seed:
        logger.warning("SEED_USER_PASSWORD não definida: usuários do seed receberam senha aleatória")


def _migrar_senhas_em_texto_puro(conexao):
    linhas = conexao.execute("SELECT id, senha FROM usuarios").fetchall()
    legadas = [
        (senhas.gerar_hash(linha["senha"]), linha["id"])
        for linha in linhas
        if linha["senha"] and not senhas.eh_hash(linha["senha"])
    ]
    if not legadas:
        return
    with conexao:
        conexao.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legadas)
    logger.info("Senhas legadas migradas para hash: %d usuário(s)", len(legadas))
