"""Validação de entrada compartilhada pelos controllers. Lança ValidacaoError (400)."""
from constants import CATEGORIA_PADRAO, CATEGORIAS_VALIDAS, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN, STATUS_VALIDOS
from utils.errors import ValidacaoError

CAMPOS_OBRIGATORIOS_PRODUTO = (
    ("nome", "Nome é obrigatório"),
    ("preco", "Preço é obrigatório"),
    ("estoque", "Estoque é obrigatório"),
)


def eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def eh_inteiro(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def exigir_objeto_json(dados, mensagem="Dados inválidos"):
    if not dados or not isinstance(dados, dict):
        raise ValidacaoError(mensagem)
    return dados


def validar_produto(dados, regras_de_cadastro):
    """Valida o corpo de produto.

    regras_de_cadastro=True aplica também o tamanho do nome e a categoria, como o cadastro original;
    a atualização original não aplicava essas duas regras e continua sem aplicar.
    """
    exigir_objeto_json(dados)
    for campo, mensagem in CAMPOS_OBRIGATORIOS_PRODUTO:
        if campo not in dados:
            raise ValidacaoError(mensagem)

    produto = {
        "nome": dados["nome"],
        "descricao": dados.get("descricao", ""),
        "preco": dados["preco"],
        "estoque": dados["estoque"],
        "categoria": dados.get("categoria", CATEGORIA_PADRAO),
    }
    _validar_tipos_produto(produto)

    if produto["preco"] < 0:
        raise ValidacaoError("Preço não pode ser negativo")
    if produto["estoque"] < 0:
        raise ValidacaoError("Estoque não pode ser negativo")
    if regras_de_cadastro:
        _validar_regras_de_cadastro(produto)
    return produto


def _validar_tipos_produto(produto):
    if not isinstance(produto["nome"], str):
        raise ValidacaoError("Nome deve ser texto")
    if not isinstance(produto["descricao"], str):
        raise ValidacaoError("Descrição deve ser texto")
    if not isinstance(produto["categoria"], str):
        raise ValidacaoError("Categoria deve ser texto")
    if not eh_numero(produto["preco"]):
        raise ValidacaoError("Preço deve ser numérico")
    if not eh_numero(produto["estoque"]):
        raise ValidacaoError("Estoque deve ser numérico")


def _validar_regras_de_cadastro(produto):
    if len(produto["nome"]) < NOME_PRODUTO_MIN:
        raise ValidacaoError("Nome muito curto")
    if len(produto["nome"]) > NOME_PRODUTO_MAX:
        raise ValidacaoError("Nome muito longo")
    if produto["categoria"] not in CATEGORIAS_VALIDAS:
        raise ValidacaoError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))


def converter_preco_opcional(valor, nome_parametro):
    """Converte o filtro de preço da busca; vazio continua sem filtro, como no original."""
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError as erro:
        raise ValidacaoError(f"Parâmetro {nome_parametro} deve ser numérico") from erro


def validar_usuario(dados):
    exigir_objeto_json(dados)
    usuario = {campo: dados.get(campo, "") for campo in ("nome", "email", "senha")}
    if not all(usuario.values()):
        raise ValidacaoError("Nome, email e senha são obrigatórios")
    if not all(isinstance(valor, str) for valor in usuario.values()):
        raise ValidacaoError("Nome, email e senha devem ser texto")
    return usuario


def validar_credenciais(dados):
    dados = dados if isinstance(dados, dict) else {}
    email = dados.get("email", "")
    senha = dados.get("senha", "")
    if not isinstance(email, str) or not isinstance(senha, str) or not email or not senha:
        raise ValidacaoError("Email e senha são obrigatórios")
    return email, senha


def validar_pedido(dados):
    exigir_objeto_json(dados)
    usuario_id = dados.get("usuario_id")
    itens = dados.get("itens", [])

    if not usuario_id:
        raise ValidacaoError("Usuario ID é obrigatório")
    if not itens:
        raise ValidacaoError("Pedido deve ter pelo menos 1 item")
    return _converter_usuario_id(usuario_id), _validar_itens(itens)


def _converter_usuario_id(usuario_id):
    if eh_inteiro(usuario_id):
        return usuario_id
    if isinstance(usuario_id, str) and usuario_id.isdigit():
        return int(usuario_id)
    raise ValidacaoError("Usuario ID inválido")


def _validar_itens(itens):
    if not isinstance(itens, list):
        raise ValidacaoError("Itens do pedido inválidos")
    for item in itens:
        if not isinstance(item, dict):
            raise ValidacaoError("Itens do pedido inválidos")
        if not eh_inteiro(item.get("produto_id")) or not eh_numero(item.get("quantidade")):
            raise ValidacaoError("Itens do pedido inválidos")
    return itens


def validar_status(dados):
    dados = dados if isinstance(dados, dict) else {}
    novo_status = dados.get("status", "")
    if not isinstance(novo_status, str) or novo_status not in STATUS_VALIDOS:
        raise ValidacaoError("Status inválido")
    return novo_status


def validar_consulta_admin(dados):
    dados = dados if isinstance(dados, dict) else {}
    consulta = dados.get("sql", "")
    if not consulta or not isinstance(consulta, str):
        raise ValidacaoError("Query não informada")
    return consulta
